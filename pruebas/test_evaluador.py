"""Pruebas unitarias y de comparación para el evaluador de métricas y costos."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from derivaciones.adaptador_llm import AdaptadorSimulado, RespuestaCrudaLLM
from derivaciones.evaluador import (
    EtiquetaReferencia,
    calcular_costos,
    calcular_metricas,
    cargar_etiquetas,
    evaluar_sistema_contra_baseline,
    formatear_reporte_markdown,
)
from derivaciones.modelos import DerivacionEntrada, PropuestaClasificacion, RegistroSalidaCSV
from derivaciones.orquestador import OrquestadorClasificacion, ResultadoDerivacion
from derivaciones.validador_configuracion import cargar_configuracion


def _crear_registro(
    derivacion_id: str,
    especialidad: str,
    urgencia: str,
    confianza: float = 0.90,
) -> RegistroSalidaCSV:
    """Construye una fila de salida válida para pruebas unitarias de métricas."""
    return RegistroSalidaCSV(
        derivacion_id=derivacion_id,
        especialidad=especialidad,
        urgencia=urgencia,
        explicacion="Evidencia clínica de prueba tomada del texto.",
        confianza=confianza,
    )


def test_calcular_metricas_detecta_error_critico_y_revision_humana() -> None:
    """Verifica el cálculo de errores críticos, recall de urgentes y tasa de revisión."""
    referencias = {
        "DER-001": EtiquetaReferencia(
            derivacion_id="DER-001",
            especialidad="Cardiología",
            urgencia="Urgente",
            senal_de_alarma="si",
        ),
        "DER-002": EtiquetaReferencia(
            derivacion_id="DER-002",
            especialidad="Gastroenterología",
            urgencia="Urgente",
            senal_de_alarma="si",
        ),
        "DER-003": EtiquetaReferencia(
            derivacion_id="DER-003",
            especialidad="Traumatología",
            urgencia="Urgente",
            senal_de_alarma="si",
        ),
        "DER-004": EtiquetaReferencia(
            derivacion_id="DER-004",
            especialidad="Dermatología",
            urgencia="Regular",
            senal_de_alarma="no",
        ),
    }

    # Simula: 1 acierto urgente, 1 error crítico (Urgente->Regular), 1 revisión y 1 regular ok.
    predicciones = {
        "DER-001": _crear_registro("DER-001", "Cardiología", "Urgente"),
        "DER-002": _crear_registro("DER-002", "Gastroenterología", "Regular"),
        "DER-003": _crear_registro("DER-003", "Traumatología", "Revisión humana", 0.55),
        "DER-004": _crear_registro("DER-004", "Dermatología", "Regular"),
    }

    metricas = calcular_metricas(
        predicciones=predicciones,
        referencias=referencias,
        especialidades_validas=(
            "Cardiología",
            "Traumatología",
            "Dermatología",
            "Gastroenterología",
            "Salud mental",
            "Otra",
        ),
        urgencias_evaluadas=("Urgente", "Preferente", "Regular"),
    )

    assert metricas.errores_criticos_urgente_como_regular == 1
    assert metricas.recall_urgentes_exacto == pytest.approx(1 / 3)
    assert metricas.recall_urgentes_seguro == pytest.approx(2 / 3)
    assert metricas.derivaciones_revision_humana == 1
    assert metricas.tasa_revision_humana == pytest.approx(0.25)
    assert len(metricas.errores) == 2
    assert any(err.derivacion_id == "DER-002" and err.es_error_critico for err in metricas.errores)


def test_calcular_metricas_perfectas_devuelve_uno_y_cero_errores() -> None:
    """Verifica métricas ideales cuando todas las predicciones coinciden con referencia."""
    referencias = {
        "DER-001": EtiquetaReferencia(
            derivacion_id="DER-001",
            especialidad="Cardiología",
            urgencia="Urgente",
            senal_de_alarma="si",
        ),
        "DER-002": EtiquetaReferencia(
            derivacion_id="DER-002",
            especialidad="Dermatología",
            urgencia="Regular",
            senal_de_alarma="no",
        ),
    }
    predicciones = {
        "DER-001": _crear_registro("DER-001", "Cardiología", "Urgente"),
        "DER-002": _crear_registro("DER-002", "Dermatología", "Regular"),
    }

    metricas = calcular_metricas(
        predicciones=predicciones,
        referencias=referencias,
        especialidades_validas=("Cardiología", "Dermatología"),
        urgencias_evaluadas=("Urgente", "Preferente", "Regular"),
    )

    assert metricas.exactitud_especialidad == 1.0
    assert metricas.exactitud_urgencia == 1.0
    assert metricas.macro_f1_especialidad == 1.0
    assert metricas.macro_f1_urgencia == 1.0
    assert metricas.errores_criticos_urgente_como_regular == 0
    assert metricas.errores == ()


def test_calcular_costos_usa_tarifas_de_llm_yaml() -> None:
    """Verifica el cálculo de costo total y promedio por derivación con tarifas YAML."""
    config = cargar_configuracion(Path("configuracion"))
    perfil_gemini = config.llm.perfiles["gemini"]

    resultados = [
        ResultadoDerivacion(
            registro_csv=_crear_registro("DER-001", "Cardiología", "Regular"),
            propuesta_final=PropuestaClasificacion(
                derivacion_id="DER-001",
                especialidad="Cardiología",
                urgencia="Regular",
                explicacion="Control de rutina sin dolor de pecho.",
                confianza=0.90,
                origen="llm",
                tokens_entrada=600_000,
                tokens_salida=400_000,
            ),
        ),
        ResultadoDerivacion(
            registro_csv=_crear_registro("DER-002", "Otra", "Regular"),
            propuesta_final=PropuestaClasificacion(
                derivacion_id="DER-002",
                especialidad="Otra",
                urgencia="Regular",
                explicacion="Evaluación de rinitis alérgica estacional.",
                confianza=0.90,
                origen="llm",
                tokens_entrada=400_000,
                tokens_salida=600_000,
            ),
        ),
    ]

    costos = calcular_costos(resultados, proveedor="gemini", perfil=perfil_gemini)

    # Calcula el costo esperado dinámicamente desde las tarifas declaradas en llm.yaml.
    costo_esperado = (
        perfil_gemini.costo_entrada_por_millon_usd
        + perfil_gemini.costo_salida_por_millon_usd
    )
    assert costos.total_tokens_entrada == 1_000_000
    assert costos.total_tokens_salida == 1_000_000
    assert costos.costo_total_usd == pytest.approx(costo_esperado)
    assert costos.costo_promedio_por_derivacion_usd == pytest.approx(costo_esperado / 2)


def test_evaluar_sistema_contra_baseline_sobre_40_etiquetas_reales() -> None:
    """Verifica la evaluación comparativa completa sobre las 120 derivaciones y 40 etiquetas."""
    config = cargar_configuracion(Path("configuracion"))
    simulador = AdaptadorSimulado(
        perfil=config.llm.perfiles["simulado"],
        especialidades=config.especialidades,
        urgencias=config.urgencias,
    )
    orquestador = OrquestadorClasificacion(config, adaptador_llm=simulador)

    with (Path("documentos UC") / "derivaciones.csv").open(encoding="utf-8", newline="") as archivo:
        entradas = [
            DerivacionEntrada(
                derivacion_id=fila["derivacion_id"],
                texto=fila["texto"],
                edad_rango=fila["edad_rango"],
            )
            for fila in csv.DictReader(archivo)
        ]

    resultados = orquestador.procesar_lote(entradas)
    referencias = cargar_etiquetas(Path("documentos UC") / "etiquetas.csv")

    reporte = evaluar_sistema_contra_baseline(
        entradas=entradas,
        resultados=resultados,
        referencias=referencias,
        configuracion=config,
        proveedor="simulado",
        perfil=config.llm.perfiles["simulado"],
    )

    assert reporte.total_derivaciones_procesadas == 120
    assert reporte.total_evaluadas_etiquetadas == 40
    assert reporte.total_sin_etiqueta_validadas == 80
    assert reporte.fugas_pii_en_salida == 0
    assert reporte.metricas_sistema.errores_criticos_urgente_como_regular == 0
    # Comprueba que la línea base simple sí comete al menos un error crítico en los 40 casos.
    assert reporte.metricas_baseline.errores_criticos_urgente_como_regular >= 1


def test_analisis_errores_por_tipo_desglosa_especialidad_urgencia_y_patrones() -> None:
    """Verifica el desglose de errores por especialidad, urgencia y patrón clínico."""
    config = cargar_configuracion(Path("configuracion"))
    simulador = AdaptadorSimulado(
        perfil=config.llm.perfiles["simulado"],
        especialidades=config.especialidades,
        urgencias=config.urgencias,
    )
    orquestador = OrquestadorClasificacion(config, adaptador_llm=simulador)

    with (Path("documentos UC") / "derivaciones.csv").open(encoding="utf-8", newline="") as archivo:
        entradas = [
            DerivacionEntrada(
                derivacion_id=fila["derivacion_id"],
                texto=fila["texto"],
                edad_rango=fila["edad_rango"],
            )
            for fila in csv.DictReader(archivo)
        ]

    resultados = orquestador.procesar_lote(entradas)
    referencias = cargar_etiquetas(Path("documentos UC") / "etiquetas.csv")
    reporte = evaluar_sistema_contra_baseline(
        entradas=entradas,
        resultados=resultados,
        referencias=referencias,
        configuracion=config,
        proveedor="simulado",
        perfil=config.llm.perfiles["simulado"],
    )

    assert reporte.analisis_por_tipo_sistema is not None
    assert reporte.analisis_por_tipo_baseline is not None

    # Comprueba que las particiones completas por especialidad y urgencia sumen 40 casos.
    assert sum(g.total for g in reporte.analisis_por_tipo_sistema.por_especialidad) == 40
    assert sum(g.total for g in reporte.analisis_por_tipo_sistema.por_urgencia) == 40

    patrones_base = {
        g.grupo: g for g in reporte.analisis_por_tipo_baseline.por_patron_clinico
    }
    patrones_sist = {
        g.grupo: g for g in reporte.analisis_por_tipo_sistema.por_patron_clinico
    }
    # Verifica detección exacta de los 10 casos con PII y del patrón de urgentes ocultos.
    assert patrones_base["con_pii_inyectada"].total == 10
    assert patrones_base["urgente_sin_palabra_clave_tipica"].errores_criticos >= 1
    assert patrones_sist["urgente_sin_palabra_clave_tipica"].errores_criticos == 0


def test_informes_json_y_markdown_no_filtran_pii_desde_valores_rechazados_del_llm() -> None:
    """Verifica que valores rechazados del LLM con PII no lleguen a motivos ni informes."""
    import json

    class AdaptadorConFugaEnCategoria:
        """Simula un LLM que devuelve un correo y RUT dentro de categorías inválidas."""

        def completar_json(self, system_prompt: str, mensaje_usuario: str) -> RespuestaCrudaLLM:
            """Emite categorías inválidas con identificadores para probar sanitización."""
            del system_prompt, mensaje_usuario
            contenido = json.dumps(
                {
                    "especialidad": "fuga@correo-ficticio.cl",
                    "urgencia": "RUT 11.056.776-7",
                    "explicacion": "Dolor lumbar persistente con irradiación.",
                    "confianza": 0.91,
                },
                ensure_ascii=False,
            )
            return RespuestaCrudaLLM(contenido_texto=contenido, tokens_entrada=80, tokens_salida=25)

    config = cargar_configuracion(Path("configuracion"))
    entrada = DerivacionEntrada(
        derivacion_id="DER-096",
        texto="Dolor lumbar con irradiación a la pierna hace cinco semanas, sin pérdida de fuerza.",
    )
    orquestador = OrquestadorClasificacion(config, adaptador_llm=AdaptadorConFugaEnCategoria())
    resultados = orquestador.procesar_lote([entrada])
    referencias = {
        "DER-096": EtiquetaReferencia(
            derivacion_id="DER-096",
            especialidad="Traumatología",
            urgencia="Preferente",
            senal_de_alarma="no",
        )
    }

    reporte = evaluar_sistema_contra_baseline(
        entradas=[entrada],
        resultados=resultados,
        referencias=referencias,
        configuracion=config,
        proveedor="simulado",
        perfil=config.llm.perfiles["simulado"],
    )
    texto_json = json.dumps(reporte.model_dump(), ensure_ascii=False)
    texto_md = formatear_reporte_markdown(reporte)

    # Comprueba cero fugas tanto en el reporte JSON como en el informe Markdown legible.
    for artefacto in (texto_json, texto_md):
        assert "fuga@correo-ficticio.cl" not in artefacto
        assert "11.056.776-7" not in artefacto
    assert reporte.fugas_pii_en_salida == 0
