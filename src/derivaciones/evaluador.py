"""Evaluador reproducible de métricas, comparación contra baseline y cálculo de costos."""

from __future__ import annotations

import csv
from collections.abc import Mapping, Sequence
from pathlib import Path

from derivaciones.anonimizador import AnonimizadorPrivacidad
from derivaciones.capa_seguridad import CapaSeguridad
from derivaciones.clasificador_reglas import ClasificadorReglas
from derivaciones.modelos import (
    ConfiguracionSistema,
    DerivacionEntrada,
    ModeloEstricto,
    PerfilLLM,
    RegistroSalidaCSV,
)
from derivaciones.orquestador import ResultadoDerivacion
from derivaciones.validador_respuesta import ValidadorRespuesta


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


class DesgloseGrupoErrores(ModeloEstricto):
    """Resume aciertos, errores y alertas de seguridad para un subgrupo de derivaciones."""

    grupo: str
    total: int
    aciertos_especialidad: int
    aciertos_urgencia: int
    errores_especialidad: int
    errores_urgencia: int
    errores_criticos: int
    revisiones_humanas: int


class AnalisisErroresPorTipo(ModeloEstricto):
    """Desglosa el desempeño por especialidad, urgencia esperada y patrón clínico."""

    por_especialidad: tuple[DesgloseGrupoErrores, ...]
    por_urgencia: tuple[DesgloseGrupoErrores, ...]
    por_patron_clinico: tuple[DesgloseGrupoErrores, ...]


class AuditoriaConfianzaItem(ModeloEstricto):
    """Registra la nota numérica objetiva y su razón clínica para auditoría."""

    derivacion_id: str
    confianza: float
    razon_confianza: str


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
    analisis_por_tipo_sistema: AnalisisErroresPorTipo | None = None
    analisis_por_tipo_baseline: AnalisisErroresPorTipo | None = None
    auditoria_confianza: tuple[AuditoriaConfianzaItem, ...] = ()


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


def clasificar_patrones_derivacion(
    entrada: DerivacionEntrada,
    referencia: EtiquetaReferencia,
    anonimizador: AnonimizadorPrivacidad,
    configuracion: ConfiguracionSistema,
    *,
    urgencia_critica: str,
) -> tuple[str, ...]:
    """Identifica patrones objetivos de dificultad usando solo las reglas cargadas desde YAML."""
    texto_normalizado = " ".join(entrada.texto.lower().split())
    patrones: list[str] = []

    # Detecta presencia de síntomas negados mediante los marcadores de urgencias.yaml.
    if any(
        marcador.lower() in texto_normalizado
        for marcador in configuracion.urgencias.marcadores_negacion
    ):
        patrones.append("con_negacion")

    # Identifica derivaciones urgentes que carecen de las palabras clave típicas del baseline.
    if referencia.urgencia == urgencia_critica and not any(
        clave.lower() in texto_normalizado
        for clave in configuracion.urgencias.reglas_baseline.urgente_palabras_clave
    ):
        patrones.append("urgente_sin_palabra_clave_tipica")

    # Registra si la derivación original contenía PII según privacidad.yaml.
    if anonimizador.anonimizar(entrada.texto).tipos_detectados:
        patrones.append("con_pii_inyectada")

    if not patrones:
        patrones.append("estandar")

    return tuple(patrones)


def _construir_desglose_grupos(
    ids_por_grupo: Mapping[str, list[str]],
    orden_grupos: Sequence[str],
    predicciones: Mapping[str, RegistroSalidaCSV],
    referencias: Mapping[str, EtiquetaReferencia],
    *,
    urgencia_critica: str,
    urgencia_regular: str,
    urgencia_revision_humana: str,
) -> tuple[DesgloseGrupoErrores, ...]:
    """Agrega conteos de aciertos y errores respetando el orden definido de grupos."""
    desglose: list[DesgloseGrupoErrores] = []
    for grupo in orden_grupos:
        ids = ids_por_grupo.get(grupo, [])
        if not ids:
            continue
        aciertos_esp = 0
        aciertos_urg = 0
        errores_criticos = 0
        revisiones = 0
        for derivacion_id in ids:
            ref = referencias[derivacion_id]
            pred = predicciones[derivacion_id]
            if pred.especialidad == ref.especialidad:
                aciertos_esp += 1
            if pred.urgencia == ref.urgencia:
                aciertos_urg += 1
            if ref.urgencia == urgencia_critica and pred.urgencia == urgencia_regular:
                errores_criticos += 1
            if pred.urgencia == urgencia_revision_humana:
                revisiones += 1

        total = len(ids)
        desglose.append(
            DesgloseGrupoErrores(
                grupo=grupo,
                total=total,
                aciertos_especialidad=aciertos_esp,
                aciertos_urgencia=aciertos_urg,
                errores_especialidad=total - aciertos_esp,
                errores_urgencia=total - aciertos_urg,
                errores_criticos=errores_criticos,
                revisiones_humanas=revisiones,
            )
        )
    return tuple(desglose)


def analizar_errores_por_tipo(
    entradas: Sequence[DerivacionEntrada],
    predicciones: Mapping[str, RegistroSalidaCSV],
    referencias: Mapping[str, EtiquetaReferencia],
    configuracion: ConfiguracionSistema,
    *,
    urgencias_evaluadas: Sequence[str],
    urgencia_critica: str,
) -> AnalisisErroresPorTipo:
    """Desglosa aciertos y errores por especialidad, urgencia y patrón clínico de derivación."""
    anonimizador = AnonimizadorPrivacidad(configuracion.privacidad)
    entradas_por_id = {entrada.derivacion_id: entrada for entrada in entradas}

    por_especialidad: dict[str, list[str]] = {}
    por_urgencia: dict[str, list[str]] = {}
    por_patron: dict[str, list[str]] = {}

    for derivacion_id in sorted(referencias):
        ref = referencias[derivacion_id]
        por_especialidad.setdefault(ref.especialidad, []).append(derivacion_id)
        por_urgencia.setdefault(ref.urgencia, []).append(derivacion_id)
        if derivacion_id in entradas_por_id:
            patrones = clasificar_patrones_derivacion(
                entradas_por_id[derivacion_id],
                ref,
                anonimizador,
                configuracion,
                urgencia_critica=urgencia_critica,
            )
            for patron in patrones:
                por_patron.setdefault(patron, []).append(derivacion_id)

    urgencia_regular = configuracion.urgencias.urgencia_por_defecto
    urgencia_revision = configuracion.urgencias.urgencia_revision_humana
    orden_patrones = (
        "urgente_sin_palabra_clave_tipica",
        "con_negacion",
        "con_pii_inyectada",
        "estandar",
    )

    return AnalisisErroresPorTipo(
        por_especialidad=_construir_desglose_grupos(
            por_especialidad,
            configuracion.especialidades.nombres_validos,
            predicciones,
            referencias,
            urgencia_critica=urgencia_critica,
            urgencia_regular=urgencia_regular,
            urgencia_revision_humana=urgencia_revision,
        ),
        por_urgencia=_construir_desglose_grupos(
            por_urgencia,
            (*urgencias_evaluadas, urgencia_revision),
            predicciones,
            referencias,
            urgencia_critica=urgencia_critica,
            urgencia_regular=urgencia_regular,
            urgencia_revision_humana=urgencia_revision,
        ),
        por_patron_clinico=_construir_desglose_grupos(
            por_patron,
            orden_patrones,
            predicciones,
            referencias,
            urgencia_critica=urgencia_critica,
            urgencia_regular=urgencia_regular,
            urgencia_revision_humana=urgencia_revision,
        ),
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
    validador = ValidadorRespuesta(configuracion.especialidades, configuracion.urgencias)
    capa_seguridad = CapaSeguridad(configuracion.especialidades, configuracion.urgencias)

    # Ejecuta la línea base sobre el texto anonimizado usando la misma escala de confianza.
    predicciones_baseline: dict[str, RegistroSalidaCSV] = {}
    for entrada in entradas:
        if entrada.derivacion_id not in referencias:
            continue
        anon = anonimizador.anonimizar(entrada.texto)
        propuesta_base = baseline.clasificar(entrada.derivacion_id, anon.texto_anonimizado)
        senales_base = capa_seguridad.detectar_senales_criticas_no_negadas(anon.texto_anonimizado)
        confianza_base = validador.calcular_confianza_objetiva(
            propuesta_base,
            anon.texto_anonimizado,
            hay_senal_critica_no_negada=bool(senales_base),
        )
        predicciones_baseline[entrada.derivacion_id] = RegistroSalidaCSV(
            derivacion_id=propuesta_base.derivacion_id,
            especialidad=propuesta_base.especialidad,
            urgencia=propuesta_base.urgencia,
            explicacion=propuesta_base.explicacion,
            confianza=confianza_base.puntaje,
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

    # Audita todas las filas generadas y sanitiza motivos/razones antes de emitir informes.
    fugas_salida = 0
    motivos_revision: list[dict[str, str]] = []
    auditoria_confianza: list[AuditoriaConfianzaItem] = []
    for item in resultados:
        es_seguro, _ = anonimizador.verificar_fila_salida(item.registro_csv)
        if not es_seguro:
            fugas_salida += 1
        if item.propuesta_final.motivo_revision is not None:
            motivo_anon = anonimizador.anonimizar(item.propuesta_final.motivo_revision)
            if motivo_anon.identificadores_residuales:
                fugas_salida += 1
            motivos_revision.append(
                {
                    "derivacion_id": item.registro_csv.derivacion_id,
                    "origen": item.propuesta_final.origen,
                    "motivo": motivo_anon.texto_anonimizado,
                }
            )
        razon_cruda = (
            item.propuesta_final.detalle_confianza or "Sin detalle de confianza registrado."
        )
        razon_anon = anonimizador.anonimizar(razon_cruda)
        if razon_anon.identificadores_residuales:
            fugas_salida += 1
        auditoria_confianza.append(
            AuditoriaConfianzaItem(
                derivacion_id=item.registro_csv.derivacion_id,
                confianza=item.registro_csv.confianza,
                razon_confianza=razon_anon.texto_anonimizado,
            )
        )

    analisis_sistema = analizar_errores_por_tipo(
        entradas=entradas,
        predicciones=predicciones_sistema,
        referencias=referencias,
        configuracion=configuracion,
        urgencias_evaluadas=urgencias_evaluadas,
        urgencia_critica=urgencia_critica,
    )
    analisis_baseline = analizar_errores_por_tipo(
        entradas=entradas,
        predicciones=predicciones_baseline,
        referencias=referencias,
        configuracion=configuracion,
        urgencias_evaluadas=urgencias_evaluadas,
        urgencia_critica=urgencia_critica,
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
        analisis_por_tipo_sistema=analisis_sistema,
        analisis_por_tipo_baseline=analisis_baseline,
        auditoria_confianza=tuple(auditoria_confianza),
    )


def _tabla_desglose_markdown(grupos: Sequence[DesgloseGrupoErrores]) -> list[str]:
    """Construye una tabla Markdown a partir de un desglose de grupos de derivación."""
    lineas = [
        "| Grupo | Total | Aciertos Esp | Aciertos Urg | Errores Urg | Urg→Reg | Rev. humana |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for item in grupos:
        lineas.append(
            f"| {item.grupo} | {item.total} | {item.aciertos_especialidad} | "
            f"{item.aciertos_urgencia} | {item.errores_urgencia} | "
            f"{item.errores_criticos} | {item.revisiones_humanas} |"
        )
    return lineas


def formatear_reporte_markdown(reporte: ReporteEvaluacion) -> str:
    """Genera un informe legible en Markdown complementario a reporte_evaluacion.json."""
    ms = reporte.metricas_sistema
    mb = reporte.metricas_baseline
    c = reporte.costos

    lineas: list[str] = [
        "# Reporte de evaluación y auditoría — Proyecto Derivaciones",
        "",
        "## Resumen general",
        "",
        f"- **Proveedor / modelo:** `{c.proveedor}/{c.modelo}`",
        f"- **Derivaciones procesadas:** {reporte.total_derivaciones_procesadas} "
        f"({reporte.total_evaluadas_etiquetadas} etiquetadas, "
        f"{reporte.total_sin_etiqueta_validadas} sin etiqueta validadas)",
        f"- **Fugas PII detectadas en salida:** {reporte.fugas_pii_en_salida}",
        f"- **Fallbacks activados (`[Respaldo]`):** {reporte.fallbacks_activados}",
        f"- **Consumo de tokens:** {c.total_tokens_entrada:,} entrada / "
        f"{c.total_tokens_salida:,} salida",
        f"- **Costo estimado:** US\\$ {c.costo_total_usd:.6f} "
        f"(promedio/derivación: US\\$ {c.costo_promedio_por_derivacion_usd:.6f})",
        "",
        "## Comparativa de desempeño (sistema vs. baseline aislado)",
        "",
        "| Métrica | Sistema completo | Baseline aislado (sin `CapaSeguridad`) |",
        "|---|---:|---:|",
        f"| Exactitud especialidad | {ms.exactitud_especialidad:.2%} | "
        f"{mb.exactitud_especialidad:.2%} |",
        f"| Exactitud urgencia | {ms.exactitud_urgencia:.2%} | {mb.exactitud_urgencia:.2%} |",
        f"| Macro-F1 especialidad (0–1) | {ms.macro_f1_especialidad:.3f} | "
        f"{mb.macro_f1_especialidad:.3f} |",
        f"| Macro-F1 urgencia (0–1) | {ms.macro_f1_urgencia:.3f} | "
        f"{mb.macro_f1_urgencia:.3f} |",
        f"| Recall urgentes exacto | {ms.recall_urgentes_exacto:.2%} | "
        f"{mb.recall_urgentes_exacto:.2%} |",
        f"| Recall urgentes seguro | {ms.recall_urgentes_seguro:.2%} | "
        f"{mb.recall_urgentes_seguro:.2%} |",
        f"| **Errores críticos (`Urgente → Regular`)** | "
        f"**{ms.errores_criticos_urgente_como_regular}** | "
        f"**{mb.errores_criticos_urgente_como_regular}** |",
        f"| Derivaciones a `Revisión humana` | {ms.derivaciones_revision_humana} "
        f"({ms.tasa_revision_humana:.1%}) | {mb.derivaciones_revision_humana} "
        f"({mb.tasa_revision_humana:.1%}) |",
        "",
    ]

    # Incluye desglose por tipo de derivación cuando el reporte dispone de esa estructura.
    if reporte.analisis_por_tipo_baseline is not None:
        lineas.extend(
            [
                "## Desglose del baseline por patrón clínico",
                "",
                *_tabla_desglose_markdown(reporte.analisis_por_tipo_baseline.por_patron_clinico),
                "",
            ]
        )

    lineas.extend(["## Discrepancias del sistema en casos etiquetados", ""])
    if not ms.errores:
        lineas.append("No se registraron discrepancias respecto de las etiquetas de referencia.")
    else:
        lineas.extend(
            [
                "| ID | Especialidad (Esp. / Pred.) | Urgencia (Esp. / Pred.) | Crítico |",
                "|---|---|---|---|",
            ]
        )
        for err in ms.errores:
            critico = "Sí" if err.es_error_critico else "No"
            lineas.append(
                f"| {err.derivacion_id} | {err.especialidad_esperada} / "
                f"{err.especialidad_predicha} | {err.urgencia_esperada} / "
                f"{err.urgencia_predicha} | {critico} |"
            )

    lineas.extend(["", "## Casos derivados a Revisión humana", ""])
    if not reporte.motivos_revision:
        lineas.append("Ninguna derivación requirió desvío automático a `Revisión humana`.")
    else:
        lineas.extend(["| ID | Origen | Motivo |", "|---|---|---|"])
        for item in reporte.motivos_revision:
            lineas.append(f"| {item['derivacion_id']} | {item['origen']} | {item['motivo']} |")

    if reporte.auditoria_confianza:
        lineas.extend(
            [
                "",
                "## Auditoría de confianza objetiva (desglose por derivación)",
                "",
                "| ID | Confianza | Razón clínica verificable |",
                "|---|---:|---|",
            ]
        )
        for aud in reporte.auditoria_confianza:
            lineas.append(
                f"| {aud.derivacion_id} | {aud.confianza:.2f} | {aud.razon_confianza} |"
            )

    return "\n".join(lineas) + "\n"
