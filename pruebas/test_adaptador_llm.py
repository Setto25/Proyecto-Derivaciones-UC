"""Pruebas unitarias para el adaptador único OpenAI-compatible y el simulador local."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from derivaciones.adaptador_llm import (
    AdaptadorOpenAICompatible,
    AdaptadorSimulado,
    ErrorAdaptadorLLM,
    crear_adaptador_llm,
)
from derivaciones.modelos import ConfiguracionLLM, ConfiguracionSistema, PerfilLLM
from derivaciones.validador_configuracion import cargar_configuracion


def _obtener_perfil_con_api_key(config: ConfiguracionSistema) -> tuple[PerfilLLM, str]:
    """Obtiene un perfil OpenAI-compatible con variable_api_key configurada desde llm.yaml."""
    perfil_activo = config.llm.perfil_activo
    if perfil_activo.tipo == "openai_compatible" and perfil_activo.variable_api_key is not None:
        return perfil_activo, perfil_activo.variable_api_key

    # Recurre al primer perfil compatible con clave declarada si el activo no la requiere.
    for perfil in config.llm.perfiles.values():
        if perfil.tipo == "openai_compatible" and perfil.variable_api_key is not None:
            return perfil, perfil.variable_api_key
    raise AssertionError("No existe un perfil openai_compatible con variable_api_key en llm.yaml")


def test_factory_crea_adaptador_compatible_para_gemini_y_simulado() -> None:
    """Verifica la selección del adaptador correcto según proveedor_activo en llm.yaml."""
    config = cargar_configuracion(Path("configuracion"))

    # Comprueba que el perfil openai_compatible instancie el adaptador HTTP estándar.
    perfil_http, _ = _obtener_perfil_con_api_key(config)
    nombre_http = next(
        nombre for nombre, perfil in config.llm.perfiles.items() if perfil == perfil_http
    )
    llm_http = ConfiguracionLLM(
        version=config.llm.version,
        proveedor_activo=nombre_http,
        perfiles=config.llm.perfiles,
    )
    adaptador_http = crear_adaptador_llm(llm_http)
    assert isinstance(adaptador_http, AdaptadorOpenAICompatible)

    # Cambia solo en memoria el proveedor activo hacia simulado para verificar la fábrica.
    llm_simulado = ConfiguracionLLM(
        version=config.llm.version,
        proveedor_activo="simulado",
        perfiles=config.llm.perfiles,
    )
    adaptador_simulado = crear_adaptador_llm(llm_simulado)
    assert isinstance(adaptador_simulado, AdaptadorSimulado)


def test_adaptador_openai_compatible_envia_payload_estandar_y_lee_tokens(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifica formato de solicitud OpenAI-compatible, headers y lectura de uso de tokens."""
    config = cargar_configuracion(Path("configuracion"))
    perfil, variable_clave = _obtener_perfil_con_api_key(config)
    monkeypatch.setenv(variable_clave, "clave-prueba-ficticia")
    captura: dict[str, object] = {}

    def manejar_peticion(request: httpx.Request) -> httpx.Response:
        # Registra ruta, autorización y cuerpo JSON enviado sin salir a la red real.
        captura["url"] = str(request.url)
        captura["auth"] = request.headers.get("Authorization")
        captura["payload"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "especialidad": "Cardiología",
                                    "urgencia": "Urgente",
                                    "explicacion": "Dolor torácico opresivo en reposo.",
                                    "confianza": 0.94,
                                },
                                ensure_ascii=False,
                            )
                        }
                    }
                ],
                "usage": {"prompt_tokens": 180, "completion_tokens": 42},
            },
        )

    cliente_mock = httpx.Client(transport=httpx.MockTransport(manejar_peticion))
    adaptador = AdaptadorOpenAICompatible(perfil, cliente_http=cliente_mock)

    respuesta = adaptador.completar_json("System prompt genérico", "Texto de derivación")

    # Valida contrato estándar /chat/completions compatible con Gemini, OpenAI y DeepSeek.
    assert str(captura["url"]).endswith("/chat/completions")
    assert captura["auth"] == "Bearer clave-prueba-ficticia"
    payload = captura["payload"]
    assert isinstance(payload, dict)
    # Compara dinámicamente contra el perfil activo cargado desde llm.yaml.
    assert payload["model"] == perfil.modelo
    assert payload["temperature"] == 0.0
    assert payload["response_format"] == {"type": "json_object"}
    assert len(payload["messages"]) == 2
    assert respuesta.tokens_entrada == 180
    assert respuesta.tokens_salida == 42
    assert "Cardiología" in respuesta.contenido_texto


def test_adaptador_falla_sin_api_key_sin_exponer_secretos(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifica error controlado cuando falta la variable de entorno de API key."""
    config = cargar_configuracion(Path("configuracion"))
    perfil, variable_clave = _obtener_perfil_con_api_key(config)
    monkeypatch.delenv(variable_clave, raising=False)
    adaptador = AdaptadorOpenAICompatible(perfil)

    # Comprueba que indique el nombre de la variable faltante para habilitar el respaldo.
    with pytest.raises(ErrorAdaptadorLLM, match=variable_clave):
        adaptador.completar_json("system", "usuario")


def test_adaptador_reintenta_error_transitorio_500_y_recupera(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifica reintento automático ante error transitorio HTTP 503 según max_reintentos."""
    config = cargar_configuracion(Path("configuracion"))
    perfil, variable_clave = _obtener_perfil_con_api_key(config)
    monkeypatch.setenv(variable_clave, "clave-prueba-ficticia")
    intentos = 0

    def manejar_con_fallo_inicial(_: httpx.Request) -> httpx.Response:
        nonlocal intentos
        intentos += 1
        if intentos == 1:
            return httpx.Response(503, json={"error": "Servicio temporalmente ocupado"})
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": '{"urgencia": "Regular"}'}}],
                "usage": {"prompt_tokens": 50, "completion_tokens": 10},
            },
        )

    cliente_mock = httpx.Client(transport=httpx.MockTransport(manejar_con_fallo_inicial))
    adaptador = AdaptadorOpenAICompatible(perfil, cliente_http=cliente_mock)

    respuesta = adaptador.completar_json("system", "usuario")

    assert intentos == 2
    assert respuesta.tokens_entrada == 50
    assert '"Regular"' in respuesta.contenido_texto


@pytest.mark.parametrize("modo_fallo", ["timeout", "http_400"])
def test_adaptador_lanza_error_en_timeout_o_http_400(
    monkeypatch: pytest.MonkeyPatch,
    modo_fallo: str,
) -> None:
    """Verifica conversión de timeouts y errores HTTP 4xx en ErrorAdaptadorLLM."""
    config = cargar_configuracion(Path("configuracion"))
    perfil, variable_clave = _obtener_perfil_con_api_key(config)
    monkeypatch.setenv(variable_clave, "clave-prueba-ficticia")

    def manejar_error(request: httpx.Request) -> httpx.Response:
        # Simula falla de red o rechazo de solicitud según el parámetro de prueba.
        if modo_fallo == "timeout":
            raise httpx.ReadTimeout("Tiempo de espera agotado", request=request)
        return httpx.Response(400, json={"error": "Solicitud inválida"})

    cliente_mock = httpx.Client(transport=httpx.MockTransport(manejar_error))
    adaptador = AdaptadorOpenAICompatible(perfil, cliente_http=cliente_mock)

    with pytest.raises(ErrorAdaptadorLLM):
        adaptador.completar_json("system", "usuario")


def test_adaptador_simulado_devuelve_json_valido_sin_red() -> None:
    """Verifica que el adaptador simulado entregue JSON estructurado sin conexión externa."""
    config = cargar_configuracion(Path("configuracion"))
    perfil_simulado = config.llm.perfiles["simulado"]
    adaptador = AdaptadorSimulado(
        perfil=perfil_simulado,
        especialidades=config.especialidades,
        urgencias=config.urgencias,
    )

    respuesta = adaptador.completar_json(
        "system",
        "Deposiciones negras y mareos desde hace dos días; examen con hemoglobina baja.",
    )

    datos = json.loads(respuesta.contenido_texto)
    assert set(datos.keys()) == {"especialidad", "urgencia", "explicacion", "confianza"}
    assert datos["especialidad"] in config.especialidades.nombres_validos
    assert datos["urgencia"] in config.urgencias.nombres_validos
    assert 0.0 <= float(datos["confianza"]) <= 1.0
