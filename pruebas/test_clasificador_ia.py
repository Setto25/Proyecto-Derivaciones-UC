"""Pruebas unitarias para el clasificador IA desacoplado de reglas fijas."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
import yaml

from derivaciones.adaptador_llm import RespuestaCrudaLLM
from derivaciones.anonimizador import AnonimizadorPrivacidad
from derivaciones.clasificador_ia import (
    SYSTEM_PROMPT,
    ClasificadorIA,
    ErrorPrivacidadSaliente,
    ErrorRespuestaIA,
)
from derivaciones.validador_configuracion import ARCHIVOS_CONFIGURACION, cargar_configuracion


class AdaptadorEspia:
    """Simula un adaptador LLM registrando prompts recibidos y devolviendo texto fijo."""

    def __init__(self, contenido: str, tokens_in: int = 100, tokens_out: int = 30) -> None:
        """Inicializa el espía con la respuesta cruda que debe retornar."""
        self.contenido = contenido
        self.tokens_in = tokens_in
        self.tokens_out = tokens_out
        self.llamadas: list[tuple[str, str]] = []

    def completar_json(self, system_prompt: str, mensaje_usuario: str) -> RespuestaCrudaLLM:
        """Registra la invocación realizada y retorna la respuesta configurada."""
        self.llamadas.append((system_prompt, mensaje_usuario))
        return RespuestaCrudaLLM(
            contenido_texto=self.contenido,
            tokens_entrada=self.tokens_in,
            tokens_salida=self.tokens_out,
        )


def _copiar_configuracion(destino: Path) -> Path:
    """Copia los cuatro YAML oficiales a un directorio temporal de prueba."""
    origen = Path("configuracion")
    for archivo in ARCHIVOS_CONFIGURACION:
        shutil.copy2(origen / archivo, destino / archivo)
    return destino


def test_system_prompt_no_contiene_categorias_ni_reglas_privacidad_hardcodeadas() -> None:
    """Verifica que el system_prompt no fije catálogos ni reglas de PII."""
    # Comprueba ausencia de especialidades fijas para preservar YAML como única fuente.
    terminos_prohibidos = (
        "Cardiología",
        "Traumatología",
        "Dermatología",
        "Gastroenterología",
        "Salud mental",
        "RUT",
        "patrones_auditoria_residual",
    )
    for termino in terminos_prohibidos:
        assert termino not in SYSTEM_PROMPT


def test_inyecta_dinamicamente_especialidades_y_urgencias_desde_yaml(tmp_path: Path) -> None:
    """Verifica que el clasificador lea categorías desde YAML al momento de construir la llamada."""
    dir_cfg = _copiar_configuracion(tmp_path)
    ruta_esp = dir_cfg / "especialidades.yaml"
    datos_esp = yaml.safe_load(ruta_esp.read_text(encoding="utf-8"))

    # Agrega una especialidad nueva solo en el YAML temporal para probar inyección dinámica.
    datos_esp["especialidades"].append(
        {
            "nombre": "Neurología",
            "descripcion": "Cefaleas complejas y trastornos convulsivos.",
            "prioridad_baseline": 7,
            "senales_explicitas_baseline": ["derivar a neurología"],
            "palabras_clave_baseline": ["convulsiones"],
        }
    )
    ruta_esp.write_text(yaml.safe_dump(datos_esp, allow_unicode=True), encoding="utf-8")

    config = cargar_configuracion(dir_cfg)
    espia = AdaptadorEspia(
        json.dumps(
            {
                "especialidad": "Neurología",
                "urgencia": "Preferente",
                "explicacion": "Refiere convulsiones recientes sin pérdida de conciencia.",
                "confianza": 0.91,
            },
            ensure_ascii=False,
        )
    )
    clasificador = ClasificadorIA(
        especialidades=config.especialidades,
        urgencias=config.urgencias,
        anonimizador=AnonimizadorPrivacidad(config.privacidad),
        adaptador=espia,
    )

    propuesta = clasificador.clasificar("DER-801", "Refiere convulsiones recientes en estudio.")

    assert propuesta.especialidad == "Neurología"
    assert len(espia.llamadas) == 1
    system_recibido, usuario_recibido = espia.llamadas[0]
    # Comprueba que las categorías vivan en el contexto dinámico y no en el system_prompt.
    assert "Neurología" not in system_recibido
    assert "Neurología" in usuario_recibido
    assert "Preferente" in usuario_recibido


def test_bloquea_envio_al_llm_si_detecta_pii_residual() -> None:
    """Verifica que ClasificadorIA aborte antes de llamar al LLM si recibe PII sin ocultar."""
    config = cargar_configuracion(Path("configuracion"))
    espia = AdaptadorEspia('{"especialidad": "Otra", "urgencia": "Regular"}')
    clasificador = ClasificadorIA(
        especialidades=config.especialidades,
        urgencias=config.urgencias,
        anonimizador=AnonimizadorPrivacidad(config.privacidad),
        adaptador=espia,
    )

    # Intenta enviar texto con RUT explícito para verificar la barrera previa a la API externa.
    with pytest.raises(ErrorPrivacidadSaliente):
        clasificador.clasificar("DER-015", "Paciente con RUT 11.056.776-7 y dolor abdominal.")

    assert len(espia.llamadas) == 0


@pytest.mark.parametrize(
    "contenido_crudo",
    [
        json.dumps(
            {
                "especialidad": "Gastroenterología",
                "urgencia": "Urgente",
                "explicacion": "Presenta deposiciones negras y hemoglobina baja.",
                "confianza": 0.93,
            },
            ensure_ascii=False,
        ),
        (
            "```json\n"
            + json.dumps(
                {
                    "especialidad": "Gastroenterología",
                    "urgencia": "Urgente",
                    "explicacion": "Presenta deposiciones negras y hemoglobina baja.",
                    "confianza": 0.93,
                },
                ensure_ascii=False,
            )
            + "\n```"
        ),
    ],
)
def test_parsea_respuesta_json_valida_y_conserva_tokens(contenido_crudo: str) -> None:
    """Verifica el parseo de JSON limpio o envuelto en bloque markdown y conteo de tokens."""
    config = cargar_configuracion(Path("configuracion"))
    espia = AdaptadorEspia(contenido_crudo, tokens_in=210, tokens_out=48)
    clasificador = ClasificadorIA(
        especialidades=config.especialidades,
        urgencias=config.urgencias,
        anonimizador=AnonimizadorPrivacidad(config.privacidad),
        adaptador=espia,
    )

    propuesta = clasificador.clasificar(
        "DER-027",
        "Deposiciones negras y mareos desde hace dos días; examen con hemoglobina baja.",
    )

    assert propuesta.derivacion_id == "DER-027"
    assert propuesta.especialidad == "Gastroenterología"
    assert propuesta.urgencia == "Urgente"
    assert propuesta.origen == "llm"
    assert propuesta.es_respaldo is False
    assert propuesta.tokens_entrada == 210
    assert propuesta.tokens_salida == 48


@pytest.mark.parametrize(
    "contenido_invalido",
    [
        "No puedo clasificar esta derivación en JSON.",
        json.dumps(
            {
                "especialidad": "Cardiología",
                "explicacion": "Falta el campo urgencia.",
                "confianza": 0.80,
            }
        ),
    ],
)
def test_lanza_error_respuesta_ia_ante_json_invalido_o_incompleto(
    contenido_invalido: str,
) -> None:
    """Verifica que respuestas corruptas o incompletas disparen ErrorRespuestaIA."""
    config = cargar_configuracion(Path("configuracion"))
    espia = AdaptadorEspia(contenido_invalido)
    clasificador = ClasificadorIA(
        especialidades=config.especialidades,
        urgencias=config.urgencias,
        anonimizador=AnonimizadorPrivacidad(config.privacidad),
        adaptador=espia,
    )

    with pytest.raises(ErrorRespuestaIA):
        clasificador.clasificar("DER-001", "Control de rutina sin dolor de pecho.")


def test_inyecta_examenes_y_reglas_de_red_desde_especialidades_yaml() -> None:
    """Verifica que exámenes y reglas de red se inyecten en el mensaje dinámico del usuario."""
    config = cargar_configuracion(Path("configuracion"))
    espia = AdaptadorEspia(
        json.dumps(
            {
                "especialidad": "Cardiología",
                "urgencia": "Regular",
                "explicacion": "Solicita certificado de aptitud para actividad física.",
                "confianza": 0.92,
            },
            ensure_ascii=False,
        )
    )
    clasificador = ClasificadorIA(
        especialidades=config.especialidades,
        urgencias=config.urgencias,
        anonimizador=AnonimizadorPrivacidad(config.privacidad),
        adaptador=espia,
    )

    clasificador.clasificar("DER-106", "Solicita certificado de aptitud para actividad física.")

    assert len(espia.llamadas) == 1
    system_recibido, usuario_recibido = espia.llamadas[0]
    # Confirma inyección viva desde YAML sin ensuciar el system_prompt.
    assert "Exámenes asociados:" in usuario_recibido
    assert "Reglas de red:" in usuario_recibido
    assert "electrocardiograma" in usuario_recibido
    assert "Exámenes asociados:" not in system_recibido


def test_inyecta_exclusiones_de_urgencia_desde_yaml() -> None:
    """Verifica que las exclusiones de urgencias.yaml se incluyan en el mensaje del usuario."""
    config = cargar_configuracion(Path("configuracion"))
    espia = AdaptadorEspia(
        json.dumps(
            {
                "especialidad": "Traumatología",
                "urgencia": "Preferente",
                "explicacion": "Dolor lumbar persistente con irradiación.",
                "confianza": 0.90,
            },
            ensure_ascii=False,
        )
    )
    clasificador = ClasificadorIA(
        especialidades=config.especialidades,
        urgencias=config.urgencias,
        anonimizador=AnonimizadorPrivacidad(config.privacidad),
        adaptador=espia,
    )

    mensaje_usuario = clasificador.construir_mensaje_usuario(
        "Dolor lumbar con irradiación a la pierna hace cinco semanas."
    )

    # Comprueba que las reglas generales de descarte provengan del YAML activo.
    assert "Exclusiones:" in mensaje_usuario
    assert "irradiación" in mensaje_usuario
