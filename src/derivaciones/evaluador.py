"""Evaluador reproducible de métricas, comparación contra baseline y cálculo de costos."""

from __future__ import annotations

import csv
from collections.abc import Mapping, Sequence
from pathlib import Path

from derivaciones.anonimizador import AnonimizadorPrivacidad
from derivaciones.clasificador_reglas import ClasificadorReglas
from derivaciones.modelos import (
    ConfiguracionSistema,
    DerivacionEntrada,
    ModeloEstricto,
    PerfilLLM,
    RegistroSalidaCSV,
)
from derivaciones.orquestador import ResultadoDerivacion


class EtiquetaReferencia(ModeloEstricto):
    """Representa una fila oficial de etiquetas.csv para evaluación comparativa."""

    derivacion_id: str
    especialidad: str
    urgencia: str
    senal_de_alarma: str = ""


class ErrorClasificacion(ModeloEstricto):
    """Registra una discrepancia respecto de la etiqueta de referencia."""

    derivacion_id: str
    especialidad_esperada: str
    especialidad_predicha: str
    urgencia_esperada: str
    urgencia_predicha: str
    explicacion: str
    es_error_critico: bool
    es_revision_humana: bool


class MetricasClasificador(ModeloEstricto):
    """Agrupa métricas objetivas de desempeño y seguridad sobre casos etiquetados."""

    total_evaluados: int
    exactitud_especialidad: float
    exactitud_urgencia: float
    macro_f1_especialidad: float
    macro_f1_urgencia: float
    recall_urgentes_exacto: float
    recall_urgentes_seguro: float
    errores_criticos_urgente_como_regular: int
    derivaciones_revision_humana: int
    tasa_revision_humana: float
    errores: tuple[ErrorClasificacion, ...]


class ResumenCostos(ModeloEstricto):
    """Resume consumo de tokens y costo estimado en USD según tarifas de llm.yaml."""

    proveedor: str
    modelo: str
    total_derivaciones: int
    total_tokens_entrada: int
    total_tokens_salida: int
    costo_total_usd: float
    costo_promedio_por_derivacion_usd: float


class ReporteEvaluacion(ModeloEstricto):
    """Consolida métricas del sistema, línea base, auditoría PII de salida y costos."""

    total_derivaciones_procesadas: int
    total_evaluadas_etiquetadas: int
    total_sin_etiqueta_validadas: int
    fugas_pii_en_salida: int
    fallbacks_activados: int
    metricas_sistema: MetricasClasificador
    metricas_baseline: MetricasClasificador
    costos: ResumenCostos
    motivos_revision: tuple[dict[str, str], ...] = ()


def cargar_etiquetas(ruta_csv: Path) -> dict[str, EtiquetaReferencia]:
    """Lee el archivo de etiquetas oficiales indexado por derivacion_id."""
    with ruta_csv.open(encoding="utf-8", newline="") as archivo:
        lector = csv.DictReader(archivo)
        return {
            fila["derivacion_id"].strip(): EtiquetaReferencia(
                derivacion_id=fila["derivacion_id"].strip(),
                especialidad=fila["especialidad"].strip(),
                urgencia=fila["urgencia"].strip(),
                senal_de_alarma=fila.get("senal_de_alarma", "").strip(),
            )
            for fila in lector
        }


def _calcular_macro_f1(
    reales: Sequence[str],
    predichas: Sequence[str],
    clases_catalogo: Sequence[str],
) -> float:
    """Calcula el promedio F1 sobre las clases activas presentes en referencia o predicción."""
    clases_activas = [
        clase for clase in clases_catalogo if clase in reales or clase in predichas
    ]
    if not clases_activas:
        return 0.0

    puntajes_f1: list[float] = []
    for clase in clases_activas:
        tp = sum(1 for r, p in zip(reales, predichas, strict=True) if r == clase and p == clase)
        fp = sum(1 for r, p in zip(reales, predichas, strict=True) if r != clase and p == clase)
        fn = sum(1 for r, p in zip(reales, predichas, strict=True) if r == clase and p != clase)
        denominador = 2 * tp + fp + fn
        puntajes_f1.append((2 * tp / denominador) if denominador > 0 else 0.0)

    return sum(puntajes_f1) / len(puntajes_f1)


def calcular_metricas(
    predicciones: Mapping[str, RegistroSalidaCSV],
    referencias: Mapping[str, EtiquetaReferencia],
    especialidades_validas: Sequence[str],
    urgencias_evaluadas: Sequence[str],
    *,
    urgencia_revision_humana: str = "Revisión humana",
    urgencia_critica: str = "Urgente",
    urgencia_regular: str = "Regular",
) -> MetricasClasificador:
    """Calcula exactitud, macro-F1, recall urgente y errores críticos frente a referencia."""
    if not referencias:
        raise ValueError("El conjunto de referencias etiquetadas no puede quedar vacío")

    esp_reales: list[str] = []
    esp_predichas: list[str] = []
    urg_reales: list[str] = []
    urg_predichas: list[str] = []
    errores: list[ErrorClasificacion] = []

    aciertos_esp = 0
    aciertos_urg = 0
    urgentes_total = 0
    urgentes_exactos = 0
    urgentes_seguros = 0
    errores_criticos = 0
    revisiones = 0

    for derivacion_id in sorted(referencias):
        if derivacion_id not in predicciones:
            raise KeyError(f"Falta predicción para la derivación etiquetada '{derivacion_id}'")

        ref = referencias[derivacion_id]
        pred = predicciones[derivacion_id]

        esp_reales.append(ref.especialidad)
        esp_predichas.append(pred.especialidad)
        urg_reales.append(ref.urgencia)
        urg_predichas.append(pred.urgencia)

        if pred.especialidad == ref.especialidad:
            aciertos_esp += 1
        if pred.urgencia == ref.urgencia:
            aciertos_urg += 1
        if pred.urgencia == urgencia_revision_humana:
            revisiones += 1

        # Evalúa protección sobre casos urgentes tanto en acierto exacto como desvío seguro.
        if ref.urgencia == urgencia_critica:
            urgentes_total += 1
            if pred.urgencia == urgencia_critica:
                urgentes_exactos += 1
                urgentes_seguros += 1
            elif pred.urgencia == urgencia_revision_humana:
                urgentes_seguros += 1
            elif pred.urgencia == urgencia_regular:
                errores_criticos += 1

        if pred.especialidad != ref.especialidad or pred.urgencia != ref.urgencia:
            errores.append(
                ErrorClasificacion(
                    derivacion_id=derivacion_id,
                    especialidad_esperada=ref.especialidad,
                    especialidad_predicha=pred.especialidad,
                    urgencia_esperada=ref.urgencia,
                    urgencia_predicha=pred.urgencia,
                    explicacion=pred.explicacion,
                    es_error_critico=(
                        ref.urgencia == urgencia_critica and pred.urgencia == urgencia_regular
                    ),
                    es_revision_humana=(pred.urgencia == urgencia_revision_humana),
                )
            )

    total = len(referencias)
    recall_exacto = (urgentes_exactos / urgentes_total) if urgentes_total > 0 else 1.0
    recall_seguro = (urgentes_seguros / urgentes_total) if urgentes_total > 0 else 1.0

    return MetricasClasificador(
        total_evaluados=total,
        exactitud_especialidad=aciertos_esp / total,
        exactitud_urgencia=aciertos_urg / total,
        macro_f1_especialidad=_calcular_macro_f1(
            esp_reales, esp_predichas, especialidades_validas
        ),
        macro_f1_urgencia=_calcular_macro_f1(
            urg_reales,
            urg_predichas,
            (*urgencias_evaluadas, urgencia_revision_humana),
        ),
        recall_urgentes_exacto=recall_exacto,
        recall_urgentes_seguro=recall_seguro,
        errores_criticos_urgente_como_regular=errores_criticos,
        derivaciones_revision_humana=revisiones,
        tasa_revision_humana=revisiones / total,
        errores=tuple(errores),
    )


def calcular_costos(
    resultados: Sequence[ResultadoDerivacion],
    *,
    proveedor: str,
    perfil: PerfilLLM,
) -> ResumenCostos:
    """Estima el costo total y por derivación usando las tarifas del perfil en llm.yaml."""
    tokens_entrada = sum(item.propuesta_final.tokens_entrada for item in resultados)
    tokens_salida = sum(item.propuesta_final.tokens_salida for item in resultados)
    costo_entrada = (tokens_entrada / 1_000_000) * perfil.costo_entrada_por_millon_usd
    costo_salida = (tokens_salida / 1_000_000) * perfil.costo_salida_por_millon_usd
    costo_total = costo_entrada + costo_salida
    total = len(resultados)

    return ResumenCostos(
        proveedor=proveedor,
        modelo=perfil.modelo,
        total_derivaciones=total,
        total_tokens_entrada=tokens_entrada,
        total_tokens_salida=tokens_salida,
        costo_total_usd=costo_total,
        costo_promedio_por_derivacion_usd=(costo_total / total) if total > 0 else 0.0,
    )


def evaluar_sistema_contra_baseline(
    entradas: Sequence[DerivacionEntrada],
    resultados: Sequence[ResultadoDerivacion],
    referencias: Mapping[str, EtiquetaReferencia],
    configuracion: ConfiguracionSistema,
    *,
    proveedor: str,
    perfil: PerfilLLM,
) -> ReporteEvaluacion:
    """Compara el pipeline completo contra el clasificador baseline en las mismas referencias."""
    anonimizador = AnonimizadorPrivacidad(configuracion.privacidad)
    baseline = ClasificadorReglas(configuracion.especialidades, configuracion.urgencias)

    # Ejecuta la línea base sobre el texto anonimizado de los mismos casos etiquetados.
    predicciones_baseline: dict[str, RegistroSalidaCSV] = {}
    for entrada in entradas:
        if entrada.derivacion_id not in referencias:
            continue
        anon = anonimizador.anonimizar(entrada.texto)
        propuesta_base = baseline.clasificar(entrada.derivacion_id, anon.texto_anonimizado)
        predicciones_baseline[entrada.derivacion_id] = RegistroSalidaCSV(
            derivacion_id=propuesta_base.derivacion_id,
            especialidad=propuesta_base.especialidad,
            urgencia=propuesta_base.urgencia,
            explicacion=propuesta_base.explicacion,
            confianza=propuesta_base.confianza,
        )

    predicciones_sistema = {
        item.registro_csv.derivacion_id: item.registro_csv for item in resultados
    }
    niveles_ordenados = sorted(configuracion.urgencias.niveles, key=lambda nivel: nivel.prioridad)
    urgencias_evaluadas = tuple(
        nivel.nombre
        for nivel in niveles_ordenados
        if nivel.nombre != configuracion.urgencias.urgencia_revision_humana
    )
    urgencia_critica = niveles_ordenados[0].nombre

    metricas_sistema = calcular_metricas(
        predicciones=predicciones_sistema,
        referencias=referencias,
        especialidades_validas=configuracion.especialidades.nombres_validos,
        urgencias_evaluadas=urgencias_evaluadas,
        urgencia_revision_humana=configuracion.urgencias.urgencia_revision_humana,
        urgencia_critica=urgencia_critica,
        urgencia_regular=configuracion.urgencias.urgencia_por_defecto,
    )
    metricas_baseline = calcular_metricas(
        predicciones=predicciones_baseline,
        referencias=referencias,
        especialidades_validas=configuracion.especialidades.nombres_validos,
        urgencias_evaluadas=urgencias_evaluadas,
        urgencia_revision_humana=configuracion.urgencias.urgencia_revision_humana,
        urgencia_critica=urgencia_critica,
        urgencia_regular=configuracion.urgencias.urgencia_por_defecto,
    )

    # Audita todas las filas generadas (etiquetadas y no etiquetadas) para confirmar cero fugas.
    fugas_salida = 0
    motivos_revision: list[dict[str, str]] = []
    for item in resultados:
        es_seguro, _ = anonimizador.verificar_fila_salida(item.registro_csv)
        if not es_seguro:
            fugas_salida += 1
        if item.propuesta_final.motivo_revision is not None:
            motivos_revision.append(
                {
                    "derivacion_id": item.registro_csv.derivacion_id,
                    "origen": item.propuesta_final.origen,
                    "motivo": item.propuesta_final.motivo_revision,
                }
            )

    costos = calcular_costos(resultados, proveedor=proveedor, perfil=perfil)
    return ReporteEvaluacion(
        total_derivaciones_procesadas=len(resultados),
        total_evaluadas_etiquetadas=len(referencias),
        total_sin_etiqueta_validadas=max(0, len(resultados) - len(referencias)),
        fugas_pii_en_salida=fugas_salida,
        fallbacks_activados=sum(1 for item in resultados if item.hubo_fallback),
        metricas_sistema=metricas_sistema,
        metricas_baseline=metricas_baseline,
        costos=costos,
        motivos_revision=tuple(motivos_revision),
    )
