"""Adaptador único OpenAI-compatible (Gemini, OpenAI, DeepSeek, Ollama) y modo simulado."""

from __future__ import annotations

import json
import os
from typing import Protocol, runtime_checkable

import httpx

from derivaciones.clasificador_reglas import ClasificadorReglas
from derivaciones.modelos import (
    ConfiguracionEspecialidades,
    ConfiguracionLLM,
    ConfiguracionUrgencias,
    ModeloEstricto,
    PerfilLLM,
)

# Códigos HTTP transitorios que ameritan reintento automático según max_reintentos.
CODIGOS_REINTENTABLES: frozenset[int] = frozenset({429, 500, 502, 503, 504})


class ErrorAdaptadorLLM(RuntimeError):
    """Representa un fallo de configuración, red, cuota o formato al consultar un LLM."""


class RespuestaCrudaLLM(ModeloEstricto):
    """Encapsula el texto crudo devuelto por el modelo y los tokens consumidos."""

    contenido_texto: str
    tokens_entrada: int = 0
    tokens_salida: int = 0


@runtime_checkable
class AdaptadorLLM(Protocol):
    """Define la interfaz común que desacopla al clasificador del proveedor concreto."""

    def completar_json(self, system_prompt: str, mensaje_usuario: str) -> RespuestaCrudaLLM:
        """Envía el prompt del sistema y del usuario esperando una respuesta JSON."""


class AdaptadorOpenAICompatible:
    """Consume endpoints /chat/completions compatibles con Gemini, OpenAI, DeepSeek y Ollama."""

    def __init__(
        self,
        perfil: PerfilLLM,
        *,
        api_key: str | None = None,
        cliente_http: httpx.Client | None = None,
    ) -> None:
        """Inicializa el adaptador con el perfil de llm.yaml y un cliente HTTP opcional."""
        self._perfil = perfil
        self._api_key = api_key
        self._cliente_http = cliente_http

    def completar_json(self, system_prompt: str, mensaje_usuario: str) -> RespuestaCrudaLLM:
        """Ejecuta la solicitud al endpoint /chat/completions con reintentos configurables."""
        clave = self._resolver_api_key()
        assert self._perfil.base_url is not None
        url = f"{self._perfil.base_url.rstrip('/')}/chat/completions"

        cabeceras: dict[str, str] = {"Content-Type": "application/json"}
        if clave:
            cabeceras["Authorization"] = f"Bearer {clave}"

        # Construye el cuerpo estándar compartido por los proveedores OpenAI-compatible.
        cuerpo: dict[str, object] = {
            "model": self._perfil.modelo,
            "temperature": self._perfil.temperatura,
            "response_format": {"type": self._perfil.formato_respuesta},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": mensaje_usuario},
            ],
        }

        total_intentos = self._perfil.max_reintentos + 1
        ultimo_error: str = "Fallo desconocido al invocar el modelo"

        for intento in range(1, total_intentos + 1):
            try:
                respuesta = self._enviar_peticion(url, cabeceras, cuerpo)
            except httpx.RequestError as error:
                ultimo_error = f"Error de conexión o timeout ({type(error).__name__})"
                if intento < total_intentos:
                    continue
                raise ErrorAdaptadorLLM(ultimo_error) from error

            if respuesta.status_code in CODIGOS_REINTENTABLES:
                ultimo_error = f"Respuesta HTTP transitoria {respuesta.status_code}"
                if intento < total_intentos:
                    continue
                raise ErrorAdaptadorLLM(ultimo_error)

            if respuesta.status_code >= 400:
                raise ErrorAdaptadorLLM(
                    f"El proveedor rechazó la solicitud con HTTP {respuesta.status_code}"
                )

            return self._parsear_respuesta_http(respuesta)

        raise ErrorAdaptadorLLM(ultimo_error)

    def _resolver_api_key(self) -> str | None:
        """Obtiene la clave desde entorno sin registrar ni exponer su valor real."""
        nombre_var = self._perfil.variable_api_key
        if nombre_var is None:
            return self._api_key
        clave = self._api_key if self._api_key is not None else os.environ.get(nombre_var)
        if not clave or not clave.strip():
            # Nombra únicamente la variable faltante para habilitar la caída controlada a respaldo.
            raise ErrorAdaptadorLLM(
                f"Variable de entorno requerida no definida: {nombre_var}"
            )
        return clave.strip()

    def _enviar_peticion(
        self,
        url: str,
        cabeceras: dict[str, str],
        cuerpo: dict[str, object],
    ) -> httpx.Response:
        """Envía el POST HTTP reutilizando cliente inyectado o abriendo uno temporal."""
        if self._cliente_http is not None:
            return self._cliente_http.post(
                url,
                headers=cabeceras,
                json=cuerpo,
                timeout=self._perfil.timeout_segundos,
            )
        with httpx.Client(timeout=self._perfil.timeout_segundos) as cliente:
            return cliente.post(url, headers=cabeceras, json=cuerpo)

    def _parsear_respuesta_http(self, respuesta: httpx.Response) -> RespuestaCrudaLLM:
        """Extrae el texto generado y el conteo de tokens del JSON OpenAI-compatible."""
        try:
            datos: object = respuesta.json()
        except ValueError as error:
            raise ErrorAdaptadorLLM("El proveedor devolvió una respuesta no JSON") from error

        if not isinstance(datos, dict):
            raise ErrorAdaptadorLLM("La respuesta HTTP del proveedor no es un objeto JSON")

        opciones = datos.get("choices")
        if not isinstance(opciones, list) or not opciones:
            raise ErrorAdaptadorLLM("La respuesta del proveedor no incluye 'choices'")

        primera = opciones[0]
        if not isinstance(primera, dict):
            raise ErrorAdaptadorLLM("Estructura inválida en 'choices[0]'")
        mensaje = primera.get("message")
        if not isinstance(mensaje, dict):
            raise ErrorAdaptadorLLM("Estructura inválida en 'choices[0].message'")

        contenido = mensaje.get("content")
        if not isinstance(contenido, str) or not contenido.strip():
            raise ErrorAdaptadorLLM("El proveedor devolvió contenido vacío")

        uso = datos.get("usage")
        tokens_entrada = 0
        tokens_salida = 0
        if isinstance(uso, dict):
            entrada_cruda = uso.get("prompt_tokens", 0)
            salida_cruda = uso.get("completion_tokens", 0)
            if isinstance(entrada_cruda, int) and entrada_cruda >= 0:
                tokens_entrada = entrada_cruda
            if isinstance(salida_cruda, int) and salida_cruda >= 0:
                tokens_salida = salida_cruda

        return RespuestaCrudaLLM(
            contenido_texto=contenido,
            tokens_entrada=tokens_entrada,
            tokens_salida=tokens_salida,
        )


class AdaptadorSimulado:
    """Proporciona respuestas JSON locales deterministas para pruebas sin red ni API key."""

    def __init__(
        self,
        perfil: PerfilLLM,
        *,
        especialidades: ConfiguracionEspecialidades | None = None,
        urgencias: ConfiguracionUrgencias | None = None,
    ) -> None:
        """Configura el simulador usando catálogos YAML cuando están disponibles."""
        self._perfil = perfil
        self._especialidades = especialidades
        self._urgencias = urgencias
        self._clasificador_base: ClasificadorReglas | None = (
            ClasificadorReglas(especialidades, urgencias)
            if especialidades is not None and urgencias is not None
            else None
        )

    def completar_json(self, system_prompt: str, mensaje_usuario: str) -> RespuestaCrudaLLM:
        """Genera una respuesta JSON válida simulando criterio clínico sin conexión externa."""
        texto_derivacion = self._extraer_texto_derivacion(mensaje_usuario)
        texto_normalizado = " ".join(texto_derivacion.lower().split())

        if self._clasificador_base is not None and self._urgencias is not None:
            propuesta = self._clasificador_base.clasificar("SIMULADO", texto_derivacion)
            especialidad = propuesta.especialidad
            urgencia = propuesta.urgencia
            explicacion = propuesta.explicacion
            confianza = max(propuesta.confianza, 0.85)

            # Evalúa señales críticas de seguridad para simular detección semántica offline.
            senal = self._detectar_senal_critica(texto_normalizado)
            if senal is not None:
                niveles = sorted(self._urgencias.niveles, key=lambda nivel: nivel.prioridad)
                urgencia = niveles[0].nombre
                confianza = 0.92
                explicacion = f"Señal crítica detectada: {senal}."
            elif self._contiene_negacion_critica(texto_normalizado):
                urgencia = self._urgencias.urgencia_por_defecto
                confianza = 0.86
                explicacion = "Síntomas de alarma negados en la derivación clínica."
        else:
            especialidad = "Otra"
            urgencia = "Regular"
            explicacion = "Clasificación simulada sin catálogo YAML explícito."
            confianza = 0.75

        carga = {
            "especialidad": especialidad,
            "urgencia": urgencia,
            "explicacion": explicacion,
            "confianza": confianza,
        }
        contenido = json.dumps(carga, ensure_ascii=False)
        tokens_entrada = max(1, len((system_prompt + " " + mensaje_usuario).split()))
        tokens_salida = max(1, len(contenido.split()))
        return RespuestaCrudaLLM(
            contenido_texto=contenido,
            tokens_entrada=tokens_entrada,
            tokens_salida=tokens_salida,
        )

    def _extraer_texto_derivacion(self, mensaje_usuario: str) -> str:
        """Extrae el texto clínico cuando viene precedido por marcador estructurado."""
        marcador = "TEXTO_DERIVACION:"
        if marcador in mensaje_usuario:
            return mensaje_usuario.split(marcador, maxsplit=1)[1].strip()
        return mensaje_usuario

    def _detectar_senal_critica(self, texto_normalizado: str) -> str | None:
        """Verifica si el texto cumple alguna señal crítica configurada en urgencias.yaml."""
        if self._urgencias is None:
            return None
        for senal in self._urgencias.senales_seguridad_critica:
            cumple = all(
                any(
                    self._aparece_sin_negacion(texto_normalizado, termino)
                    for termino in grupo
                )
                for grupo in senal.requiere_todos
            )
            if cumple:
                return senal.descripcion
        return None

    def _contiene_negacion_critica(self, texto_normalizado: str) -> bool:
        """Comprueba si términos críticos aparecen negados explícitamente en la frase."""
        if self._urgencias is None:
            return False
        for marcador in self._urgencias.marcadores_negacion:
            prefijo = marcador.lower()
            for clave in self._urgencias.reglas_baseline.urgente_palabras_clave:
                if f"{prefijo}{clave.lower()}" in texto_normalizado:
                    return True
        return False

    def _aparece_sin_negacion(self, texto_normalizado: str, termino: str) -> bool:
        """Comprueba presencia del término verificando que no lleve un marcador de negación."""
        if self._urgencias is None:
            return termino.lower() in texto_normalizado
        objetivo = termino.lower()
        posicion = texto_normalizado.find(objetivo)
        if posicion == -1:
            return False
        ventana = texto_normalizado[max(0, posicion - 20) : posicion]
        return not any(
            marcador.lower() in ventana for marcador in self._urgencias.marcadores_negacion
        )


def crear_adaptador_llm(
    config_llm: ConfiguracionLLM,
    *,
    especialidades: ConfiguracionEspecialidades | None = None,
    urgencias: ConfiguracionUrgencias | None = None,
    cliente_http: httpx.Client | None = None,
) -> AdaptadorLLM:
    """Construye el adaptador correspondiente al proveedor activo definido en llm.yaml."""
    perfil = config_llm.perfil_activo
    if perfil.tipo == "simulado":
        return AdaptadorSimulado(
            perfil=perfil,
            especialidades=especialidades,
            urgencias=urgencias,
        )
    return AdaptadorOpenAICompatible(perfil=perfil, cliente_http=cliente_http)
