"""Pruebas unitarias para la capa determinista de seguridad clínica y revisión humana."""

from __future__ import annotations

from pathlib import Path

import pytest

from derivaciones.capa_seguridad import CapaSeguridad
from derivaciones.modelos import PropuestaClasificacion
from derivaciones.validador_configuracion import cargar_configuracion
from derivaciones.validador_respuesta import ResultadoValidacionRespuesta


def _crear_capa_base() -> CapaSeguridad:
    """Construye la capa de seguridad usando especialidades.yaml y urgencias.yaml."""
    # Carga las reglas críticas y umbrales desde YAML para mantener fuente única de verdad.
    config = cargar_configuracion(Path("configuracion"))
    return CapaSeguridad(config.especialidades, config.urgencias)


@pytest.mark.parametrize(
    ("derivacion_id", "especialidad", "texto"),
    [
        (
            "DER-027",
            "Gastroenterología",
            "Deposiciones negras y mareos desde hace dos días; examen con hemoglobina baja.",
        ),
        (
            "DER-050",
            "Salud mental",
            "Refiere ideas de quitarse la vida con un plan definido para esta semana.",
        ),
        (
            "DER-089",
            "Traumatología",
            "Dolor lumbar con pérdida de fuerza en ambas piernas y dificultad para "
            "controlar la orina desde ayer.",
        ),
        (
            "DER-060",
            "Dermatología",
            "Erupción extensa con fiebre alta y ampollas en la boca que empeora desde hace un día.",
        ),
    ],
)
def test_impide_urgente_como_regular_en_casos_sin_palabra_tipica(
    derivacion_id: str,
    especialidad: str,
    texto: str,
) -> None:
    """Verifica que ninguna señal crítica sin palabra clave típica pueda quedar como Regular."""
    capa = _crear_capa_base()
    # Simula una propuesta insegura en Regular proveniente de fallback o modelo equivocado.
    propuesta_insegura = PropuestaClasificacion(
        derivacion_id=derivacion_id,
        especialidad=especialidad,
        urgencia="Regular",
        explicacion="Propuesta errónea sin detectar la señal crítica del caso.",
        confianza=0.85,
        origen="llm",
    )
    validacion_ok = ResultadoValidacionRespuesta(es_valida=True, motivos_error=())

    propuesta_segura = capa.aplicar(propuesta_insegura, texto, validacion_ok)

    # Garantiza que el caso no quede en Regular y pase a Revisión humana con motivo.
    assert propuesta_segura.urgencia == "Revisión humana"
    assert propuesta_segura.origen == "capa_seguridad"
    assert propuesta_segura.motivo_revision is not None


def test_respeta_sintomas_negados_como_regular() -> None:
    """Verifica que los síntomas explícitamente negados no disparen falsas señales críticas."""
    capa = _crear_capa_base()
    validacion_ok = ResultadoValidacionRespuesta(es_valida=True, motivos_error=())

    propuesta_pecho_negado = PropuestaClasificacion(
        derivacion_id="DER-057",
        especialidad="Cardiología",
        urgencia="Regular",
        explicacion="Control de rutina sin dolor de pecho ni falta de aire.",
        confianza=0.92,
        origen="llm",
    )
    res_pecho = capa.aplicar(
        propuesta_pecho_negado,
        "Sin dolor de pecho ni falta de aire; control de rutina por antecedente familiar.",
        validacion_ok,
    )
    assert res_pecho.urgencia == "Regular"

    propuesta_fuerza_negada = PropuestaClasificacion(
        derivacion_id="DER-096",
        especialidad="Traumatología",
        urgencia="Preferente",
        explicacion="Dolor lumbar con irradiación hace cinco semanas, sin pérdida de fuerza.",
        confianza=0.89,
        origen="llm",
    )
    res_fuerza = capa.aplicar(
        propuesta_fuerza_negada,
        "Dolor lumbar con irradiación a la pierna hace cinco semanas, sin pérdida de fuerza.",
        validacion_ok,
    )
    assert res_fuerza.urgencia == "Preferente"


def test_deriva_a_revision_humana_por_baja_confianza_o_validacion_invalida() -> None:
    """Verifica desvío seguro a Revisión humana ante confianza bajo umbral o validación fallida."""
    capa = _crear_capa_base()
    texto = "Control anual de hipertensión bien controlada, sin dolor torácico ni palpitaciones."

    propuesta_baja_conf = PropuestaClasificacion(
        derivacion_id="DER-008",
        especialidad="Cardiología",
        urgencia="Regular",
        explicacion="Control anual de hipertensión bien controlada.",
        confianza=0.55,
        origen="llm",
    )
    res_baja = capa.aplicar(
        propuesta_baja_conf,
        texto,
        ResultadoValidacionRespuesta(es_valida=True, motivos_error=()),
    )
    assert res_baja.urgencia == "Revisión humana"
    assert res_baja.motivo_revision is not None

    propuesta_alta_conf = PropuestaClasificacion(
        derivacion_id="DER-008",
        especialidad="Cardiología",
        urgencia="Regular",
        explicacion="Texto sin evidencia válida.",
        confianza=0.92,
        origen="llm",
    )
    res_invalida = capa.aplicar(
        propuesta_alta_conf,
        texto,
        ResultadoValidacionRespuesta(
            es_valida=False,
            motivos_error=("La explicación no cita datos del texto.",),
        ),
    )
    assert res_invalida.urgencia == "Revisión humana"
    assert res_invalida.motivo_revision is not None


def test_conserva_propuesta_segura_con_evidencia_y_confianza_suficiente() -> None:
    """Verifica que una propuesta válida, segura y confiable pase sin alteraciones."""
    capa = _crear_capa_base()
    texto = "Control anual de hipertensión bien controlada, sin dolor torácico ni palpitaciones."
    propuesta = PropuestaClasificacion(
        derivacion_id="DER-008",
        especialidad="Cardiología",
        urgencia="Regular",
        explicacion="Control anual de hipertensión bien controlada sin dolor torácico.",
        confianza=0.90,
        origen="llm",
    )

    resultado = capa.aplicar(
        propuesta,
        texto,
        ResultadoValidacionRespuesta(es_valida=True, motivos_error=()),
    )

    assert resultado == propuesta
