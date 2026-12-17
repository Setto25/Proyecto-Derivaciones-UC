"""Pruebas unitarias para el validador de respuestas, categorías y citas textuales."""

from __future__ import annotations

from pathlib import Path

import pytest

from derivaciones.modelos import PropuestaClasificacion
from derivaciones.validador_configuracion import cargar_configuracion
from derivaciones.validador_respuesta import ValidadorRespuesta


def _crear_validador_base() -> ValidadorRespuesta:
    """Construye el validador usando la configuración oficial vigente en YAML."""
    # Carga catálogos y límites directamente desde YAML como única fuente de verdad.
    config = cargar_configuracion(Path("configuracion"))
    return ValidadorRespuesta(config.especialidades, config.urgencias)


def test_valida_propuesta_con_categorias_yaml_y_cita_textual() -> None:
    """Verifica que una propuesta válida con evidencia textual sea aprobada."""
    validador = _crear_validador_base()
    texto = "Paciente con dolor torácico opresivo en reposo desde hace 2 horas, con sudoración."
    propuesta = PropuestaClasificacion(
        derivacion_id="DER-040",
        especialidad="Cardiología",
        urgencia="Urgente",
        explicacion="Presenta dolor torácico opresivo en reposo con sudoración.",
        confianza=0.94,
        origen="llm",
    )

    resultado = validador.validar(propuesta, texto)

    assert resultado.es_valida is True
    assert resultado.motivos_error == ()


@pytest.mark.parametrize(
    ("especialidad", "urgencia", "esperado"),
    [
        ("Neurocirugía", "Urgente", "especialidad"),
        ("Cardiología", "Inmediata", "urgencia"),
    ],
)
def test_rechaza_especialidad_o_urgencia_fuera_de_yaml(
    especialidad: str,
    urgencia: str,
    esperado: str,
) -> None:
    """Verifica el rechazo de categorías que no pertenecen a los catálogos YAML."""
    validador = _crear_validador_base()
    texto = "Dolor torácico opresivo en reposo desde hace 2 horas."
    propuesta = PropuestaClasificacion(
        derivacion_id="DER-040",
        especialidad=especialidad,
        urgencia=urgencia,
        explicacion="Presenta dolor torácico opresivo en reposo.",
        confianza=0.90,
        origen="llm",
    )

    resultado = validador.validar(propuesta, texto)

    assert resultado.es_valida is False
    assert any(esperado in motivo.lower() for motivo in resultado.motivos_error)


def test_rechaza_explicacion_sin_cita_del_texto() -> None:
    """Verifica que una explicación genérica sin palabras significativas del texto sea rechazada."""
    validador = _crear_validador_base()
    texto = "Fractura expuesta de tibia tras una caída, con sangrado y deformidad visible."
    propuesta = PropuestaClasificacion(
        derivacion_id="DER-015",
        especialidad="Traumatología",
        urgencia="Urgente",
        explicacion="Evaluación clínica prioritaria según protocolo general vigente.",
        confianza=0.89,
        origen="llm",
    )

    resultado = validador.validar(propuesta, texto)

    # Comprueba que la falta de cita textual explícita invalide la respuesta del modelo.
    assert resultado.es_valida is False
    assert any("cita" in motivo.lower() for motivo in resultado.motivos_error)


def test_rechaza_explicacion_mayor_al_limite_yaml() -> None:
    """Verifica que el validador rechace explicaciones que superen max_palabras_explicacion."""
    validador = _crear_validador_base()
    texto = "Control anual de hipertensión bien controlada, sin dolor torácico ni palpitaciones."
    explicacion_larga = "hipertensión " + " ".join(f"detalle{i}" for i in range(1, 31))
    propuesta = PropuestaClasificacion(
        derivacion_id="DER-008",
        especialidad="Cardiología",
        urgencia="Regular",
        explicacion=explicacion_larga,
        confianza=0.91,
        origen="llm",
    )

    resultado = validador.validar(propuesta, texto)

    assert resultado.es_valida is False
    assert any("palabras" in motivo.lower() for motivo in resultado.motivos_error)
