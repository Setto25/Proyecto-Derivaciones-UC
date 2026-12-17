"""Clasificador basado en LLM que inyecta reglas y catálogos dinámicamente desde YAML."""

from __future__ import annotations

import json
import re

from derivaciones.adaptador_llm import AdaptadorLLM
from derivaciones.anonimizador import AnonimizadorPrivacidad
from derivaciones.modelos import (
    ConfiguracionEspecialidades,
    ConfiguracionUrgencias,
    PropuestaClasificacion,
)

# Define instrucciones genéricas sin categorías fijas ni reglas de privacidad.
SYSTEM_PROMPT_GENERICO: str = (
    "Eres un asistente de apoyo para priorización de derivaciones médicas ficticias. "
    "Usa únicamente las listas de especialidades y niveles de urgencia entregadas en el mensaje "
    "del usuario. Evalúa el cuadro clínico completo: distingue síntomas presentes de síntomas "
    "negados (por ejemplo 'sin dolor...' o 'sin ideas de...') e ignora texto administrativo de "
    "rutina. Si existe duda clínica, prioriza el resultado seguro indicado en la guía de niveles. "
    "Responde estrictamente con un objeto JSON válido que contenga exactamente las claves: "
    "'especialidad', 'urgencia', 'explicacion' y 'confianza' (número decimal entre 0.0 y 1.0). "
    "La explicación debe citar al menos un dato clínico del texto y respetar el máximo de palabras "
    "indicado."
)

PATRON_BLOQUE_JSON = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL | re.IGNORECASE)


class ErrorPrivacidadSaliente(ValueError):
    """Indica intento de enviar texto con identificadores residuales hacia un modelo externo."""


class ErrorRespuestaIA(ValueError):
    """Indica que la respuesta devuelta por el LLM no cumple la estructura JSON esperada."""


class ClasificadorIA:
    """Construye solicitudes dinámicas desde YAML, protege PII saliente y parsea respuestas."""

    def __init__(
        self,
        especialidades: ConfiguracionEspecialidades,
        urgencias: ConfiguracionUrgencias,
        anonimizador: AnonimizadorPrivacidad,
        adaptador: AdaptadorLLM,
    ) -> None:
        """Inicializa el clasificador inyectando configuraciones YAML y adaptador LLM."""
        self._especialidades = especialidades
        self._urgencias = urgencias
        self._anonimizador = anonimizador
        self._adaptador = adaptador

    def construir_mensaje_usuario(self, texto_anonimizado: str) -> str:
        """Inyecta especialidades y criterios de urgencia desde YAML junto al texto clínico."""
        lineas_esp = [
            f"- {item.nombre}: {item.descripcion}"
            for item in self._especialidades.especialidades
        ]
        lineas_urg: list[str] = []
        for nivel in sorted(self._urgencias.niveles, key=lambda item: item.prioridad):
            criterios = "; ".join(nivel.criterios)
            lineas_urg.append(f"- {nivel.nombre}: {nivel.descripcion} Criterios: {criterios}")

        # Arma el contexto vivo desde YAML para que cambios de configuración no requieran código.
        secciones = [
            "ESPECIALIDADES PERMITIDAS:",
            *lineas_esp,
            "",
            "NIVELES DE URGENCIA PERMITIDOS:",
            *lineas_urg,
            "",
            (
                f"REGLAS DE SALIDA: 'explicacion' con máximo "
                f"{self._urgencias.max_palabras_explicacion} palabras citando datos del texto; "
                "'confianza' entre 0.0 y 1.0."
            ),
            "",
            "TEXTO_DERIVACION:",
            texto_anonimizado,
        ]
        return "\n".join(secciones)

    def clasificar(self, derivacion_id: str, texto_anonimizado: str) -> PropuestaClasificacion:
        """Verifica cero PII saliente, invoca al adaptador LLM y parsea la respuesta JSON."""
        # Aplica barrera bloqueante antes de construir o enviar cualquier prompt al proveedor.
        residuales = self._anonimizador.detectar_identificadores_residuales(texto_anonimizado)
        if residuales:
            raise ErrorPrivacidadSaliente(
                f"Bloqueado envío al LLM por identificadores residuales: {', '.join(residuales)}"
            )

        mensaje_usuario = self.construir_mensaje_usuario(texto_anonimizado)
        respuesta = self._adaptador.completar_json(SYSTEM_PROMPT_GENERICO, mensaje_usuario)
        datos = self._parsear_json_respuesta(respuesta.contenido_texto)

        especialidad = self._exigir_texto(datos, "especialidad")
        urgencia = self._exigir_texto(datos, "urgencia")
        explicacion = self._exigir_texto(datos, "explicacion")
        confianza = self._exigir_confianza(datos)

        return PropuestaClasificacion(
            derivacion_id=derivacion_id,
            especialidad=especialidad,
            urgencia=urgencia,
            explicacion=explicacion,
            confianza=confianza,
            origen="llm",
            es_respaldo=False,
            tokens_entrada=respuesta.tokens_entrada,
            tokens_salida=respuesta.tokens_salida,
        )

    def _parsear_json_respuesta(self, contenido_texto: str) -> dict[str, object]:
        """Limpia envoltorios markdown opcionales y decodifica el objeto JSON del modelo."""
        limpio = contenido_texto.strip()
        coincidencia = PATRON_BLOQUE_JSON.match(limpio)
        if coincidencia:
            limpio = coincidencia.group(1).strip()

        try:
            datos: object = json.loads(limpio)
        except ValueError as error:
            raise ErrorRespuestaIA("La respuesta del LLM no contiene JSON válido") from error

        if not isinstance(datos, dict):
            raise ErrorRespuestaIA("La respuesta del LLM debe ser un objeto JSON")
        return {str(clave): valor for clave, valor in datos.items()}

    def _exigir_texto(self, datos: dict[str, object], clave: str) -> str:
        """Extrae una cadena no vacía del JSON devuelto por el modelo."""
        valor = datos.get(clave)
        if not isinstance(valor, str) or not valor.strip():
            raise ErrorRespuestaIA(f"Falta o es inválido el campo de texto '{clave}'")
        return " ".join(valor.split())

    def _exigir_confianza(self, datos: dict[str, object]) -> float:
        """Extrae una confianza numérica en el rango [0.0, 1.0] rechazando booleanos."""
        valor = datos.get("confianza")
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ErrorRespuestaIA("Falta o es inválido el campo numérico 'confianza'")
        numero = float(valor)
        if numero < 0.0 or numero > 1.0:
            raise ErrorRespuestaIA("El campo 'confianza' quedó fuera del rango [0.0, 1.0]")
        return numero
