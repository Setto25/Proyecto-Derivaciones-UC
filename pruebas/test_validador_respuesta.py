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


def test_confianza_objetiva_es_identica_para_llm_y_baseline_y_entrega_razon() -> None:
    """Verifica que la escala de 3 dimensiones puntúe igual LLM y baseline con razón auditable."""
    validador = _crear_validador_base()
    texto_explicito = "Consulta por miopía y control de la vista; derivar a oftalmología."
    propuesta_llm = PropuestaClasificacion(
        derivacion_id="DER-114",
        especialidad="Otra",
        urgencia="Regular",
        explicacion="Consulta por miopía; derivar a oftalmología.",
        confianza=0.12,
        origen="llm",
    )
    propuesta_reglas = PropuestaClasificacion(
        derivacion_id="DER-114",
        especialidad="Otra",
        urgencia="Regular",
        explicacion="Coincidencia por reglas en: derivar a oftalmología.",
        confianza=0.99,
        origen="baseline",
    )

    res_llm = validador.calcular_confianza_objetiva(
        propuesta_llm,
        texto_explicito,
        hay_senal_critica_no_negada=False,
    )
    res_reglas = validador.calcular_confianza_objetiva(
        propuesta_reglas,
        texto_explicito,
        hay_senal_critica_no_negada=False,
    )

    # Comprueba puntuación idéntica independiente de la confianza original de cada motor.
    assert res_llm == res_reglas
    assert res_llm.puntaje == pytest.approx(1.0)
    assert "derivación explícita en catálogo (0.40)" in res_llm.razon


def test_confianza_objetiva_penaliza_ambiguos_administrativos_y_conflicto_critico() -> None:
    """Verifica que textos administrativos, ambiguos y conflictos críticos queden bajo 0.70."""
    validador = _crear_validador_base()

    # Caso 1: derivación breve pero válida conserva puntaje sobre el umbral 0.70.
    res_breve = validador.calcular_confianza_objetiva(
        PropuestaClasificacion(
            derivacion_id="DER-047",
            especialidad="Dermatología",
            urgencia="Regular",
            explicacion="Acné leve; quiere evaluar tratamiento.",
            confianza=0.50,
            origen="llm",
        ),
        "Acné leve; quiere evaluar tratamiento.",
        hay_senal_critica_no_negada=False,
    )
    assert res_breve.puntaje >= 0.85

    # Caso 2: texto solo administrativo sin términos clínicos ni respaldo de especialidad.
    res_admin = validador.calcular_confianza_objetiva(
        PropuestaClasificacion(
            derivacion_id="AMB-004",
            especialidad="Otra",
            urgencia="Regular",
            explicacion="Prefiere horario de tarde.",
            confianza=0.95,
            origen="llm",
        ),
        (
            "Derivación desde atención primaria. "
            "La persona prefiere ser contactada por el centro para coordinar la hora."
        ),
        hay_senal_critica_no_negada=False,
    )
    assert res_admin.puntaje == pytest.approx(0.35)

    # Caso 3: texto clínicamente ambiguo sin respaldo de especialidad queda bajo 0.70.
    res_ambiguo = validador.calcular_confianza_objetiva(
        PropuestaClasificacion(
            derivacion_id="AMB-005",
            especialidad="Otra",
            urgencia="Regular",
            explicacion="Malestar general inespecífico.",
            confianza=0.95,
            origen="llm",
        ),
        (
            "Refiere malestar general inespecífico desde hace algunos días; "
            "solicita evaluación médica."
        ),
        hay_senal_critica_no_negada=False,
    )
    assert res_ambiguo.puntaje == pytest.approx(0.60)

    # Caso 4: propuesta Regular con señal crítica no negada pierde coherencia de urgencia.
    res_conflicto = validador.calcular_confianza_objetiva(
        PropuestaClasificacion(
            derivacion_id="DER-027",
            especialidad="Gastroenterología",
            urgencia="Regular",
            explicacion="Deposiciones negras y hemoglobina baja.",
            confianza=0.95,
            origen="baseline",
        ),
        "Deposiciones negras y mareos desde hace dos días; examen con hemoglobina baja.",
        hay_senal_critica_no_negada=True,
    )
    assert res_conflicto.puntaje == pytest.approx(0.60)
    assert "conflicto con señal crítica" in res_conflicto.razon


def test_rechaza_explicacion_con_una_sola_palabra_aislada_y_hallazgo_inventado() -> None:
    """Verifica que compartir solo una palabra aislada sin fragmento contiguo sea rechazado."""
    validador = _crear_validador_base()
    texto = "Control anual de paciente con hipertensión bien controlada, sin dolor torácico."
    propuesta = PropuestaClasificacion(
        derivacion_id="DER-059",
        especialidad="Cardiología",
        urgencia="Preferente",
        explicacion="Hipertensión descompensada con crisis severa persistente.",
        confianza=0.90,
        origen="llm",
    )

    resultado = validador.validar(propuesta, texto)

    assert resultado.es_valida is False
    assert any("cita literal" in motivo.lower() for motivo in resultado.motivos_error)


def test_rechaza_explicacion_que_omite_negacion_de_sintoma_citado() -> None:
    """Verifica rechazo cuando la explicación afirma un síntoma que el texto original negaba."""
    validador = _crear_validador_base()
    texto = "Sin dolor de pecho ni falta de aire; control de rutina por antecedente familiar."
    propuesta = PropuestaClasificacion(
        derivacion_id="DER-057",
        especialidad="Cardiología",
        urgencia="Urgente",
        explicacion="Refiere dolor de pecho y control de rutina por antecedente familiar.",
        confianza=0.90,
        origen="llm",
    )

    resultado = validador.validar(propuesta, texto)

    assert resultado.es_valida is False
    assert any("negación" in motivo.lower() for motivo in resultado.motivos_error)
