"""Interfaz de línea de comandos para clasificar derivaciones y generar salida.csv."""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from dotenv import load_dotenv

from derivaciones.adaptador_llm import AdaptadorLLM
from derivaciones.evaluador import (
    ReporteEvaluacion,
    cargar_etiquetas,
    evaluar_sistema_contra_baseline,
    formatear_reporte_markdown,
)
from derivaciones.modelos import (
    COLUMNAS_SALIDA_CSV,
    ConfiguracionLLM,
    ConfiguracionSistema,
    DerivacionEntrada,
)
from derivaciones.orquestador import OrquestadorClasificacion, ResultadoDerivacion
from derivaciones.validador_configuracion import ErrorConfiguracion, cargar_configuracion


def cargar_derivaciones_csv(ruta_csv: Path) -> list[DerivacionEntrada]:
    """Lee el archivo de derivaciones médicas ficticias validando cada fila de entrada."""
    with ruta_csv.open(encoding="utf-8", newline="") as archivo:
        lector = csv.DictReader(archivo)
        return [
            DerivacionEntrada(
                derivacion_id=fila["derivacion_id"],
                texto=fila.get("texto") or "",
                edad_rango=fila.get("edad_rango") or "",
            )
            for fila in lector
        ]


def exportar_salida_csv(
    resultados: Sequence[ResultadoDerivacion],
    ruta_salida: Path,
) -> Path:
    """Escribe el archivo CSV final conforme a formato_salida.md en codificación UTF-8."""
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    with ruta_salida.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(COLUMNAS_SALIDA_CSV))
        escritor.writeheader()
        for item in resultados:
            escritor.writerow(item.registro_csv.a_diccionario_csv())
    return ruta_salida


def ejecutar_pipeline(
    *,
    ruta_derivaciones: Path,
    ruta_etiquetas: Path,
    directorio_config: Path,
    ruta_salida_csv: Path,
    ruta_reporte_json: Path,
    proveedor_override: str | None = None,
    adaptador_llm: AdaptadorLLM | None = None,
    mostrar_progreso: bool = False,
) -> ReporteEvaluacion:
    """Ejecuta el flujo completo de carga, clasificación, exportación y evaluación."""
    # Carga variables de .env local respetando variables ya definidas en el entorno.
    load_dotenv(override=False)
    configuracion = cargar_configuracion(directorio_config)

    if proveedor_override is not None:
        if proveedor_override not in configuracion.llm.perfiles:
            raise ErrorConfiguracion(
                f"El proveedor '{proveedor_override}' no está definido en llm.yaml"
            )
        llm_actualizado = ConfiguracionLLM(
            version=configuracion.llm.version,
            proveedor_activo=proveedor_override,
            perfiles=configuracion.llm.perfiles,
        )
        configuracion = ConfiguracionSistema(
            privacidad=configuracion.privacidad,
            especialidades=configuracion.especialidades,
            urgencias=configuracion.urgencias,
            llm=llm_actualizado,
        )

    entradas = cargar_derivaciones_csv(ruta_derivaciones)
    orquestador = OrquestadorClasificacion(configuracion, adaptador_llm=adaptador_llm)

    callback_progreso: Callable[[int, int, ResultadoDerivacion], None] | None = None
    if mostrar_progreso:
        inicio = time.monotonic()
        perfil = configuracion.llm.perfil_activo
        print(
            f"Iniciando clasificación de {len(entradas)} derivaciones con "
            f"{configuracion.llm.proveedor_activo}/{perfil.modelo}...",
            flush=True,
        )

        def _reportar_avance(indice: int, total: int, resultado: ResultadoDerivacion) -> None:
            # Muestra únicamente ID, categorías y modo sin imprimir texto clínico ni PII.
            transcurrido = time.monotonic() - inicio
            modo = "respaldo" if resultado.hubo_fallback else resultado.propuesta_final.origen
            reg = resultado.registro_csv
            print(
                f"[{indice:3d}/{total}] {reg.derivacion_id} -> {reg.especialidad} | "
                f"{reg.urgencia} ({modo}) [{transcurrido:.1f}s]",
                flush=True,
            )

        callback_progreso = _reportar_avance

    resultados = orquestador.procesar_lote(entradas, callback_progreso=callback_progreso)

    exportar_salida_csv(resultados, ruta_salida_csv)

    referencias = cargar_etiquetas(ruta_etiquetas)
    reporte = evaluar_sistema_contra_baseline(
        entradas=entradas,
        resultados=resultados,
        referencias=referencias,
        configuracion=configuracion,
        proveedor=configuracion.llm.proveedor_activo,
        perfil=configuracion.llm.perfil_activo,
    )

    ruta_reporte_json.parent.mkdir(parents=True, exist_ok=True)
    ruta_reporte_json.write_text(
        json.dumps(reporte.model_dump(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    # Genera además una versión en Markdown legible para revisión humana y auditoría clínica.
    ruta_reporte_md = ruta_reporte_json.with_suffix(".md")
    ruta_reporte_md.write_text(formatear_reporte_markdown(reporte), encoding="utf-8")
    return reporte


def _construir_parser() -> argparse.ArgumentParser:
    """Define los argumentos CLI con rutas predeterminadas del proyecto."""
    parser = argparse.ArgumentParser(
        description="Clasifica y prioriza derivaciones médicas ficticias generando salida.csv."
    )
    parser.add_argument(
        "--derivaciones",
        type=Path,
        default=Path("documentos UC") / "derivaciones.csv",
        help="Ruta al archivo CSV de derivaciones de entrada.",
    )
    parser.add_argument(
        "--etiquetas",
        type=Path,
        default=Path("documentos UC") / "etiquetas.csv",
        help="Ruta al archivo CSV con las 40 etiquetas de referencia.",
    )
    parser.add_argument(
        "--configuracion",
        type=Path,
        default=Path("configuracion"),
        help="Directorio que contiene los archivos YAML de configuración.",
    )
    parser.add_argument(
        "--salida-csv",
        type=Path,
        default=Path("salidas") / "salida.csv",
        help="Ruta donde se exportará el CSV oficial de salida.",
    )
    parser.add_argument(
        "--reporte-json",
        type=Path,
        default=Path("salidas") / "reporte_evaluacion.json",
        help="Ruta donde se guardará el reporte comparativo de métricas y costos.",
    )
    parser.add_argument(
        "--proveedor",
        type=str,
        default=None,
        help="Perfil de llm.yaml a usar en esta corrida (ej. gemini, openai, simulado).",
    )
    parser.add_argument(
        "--sin-progreso",
        action="store_true",
        help="Desactiva el indicador de avance por derivación en consola.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Ejecuta el clasificador desde consola retornando 0 en éxito o 1 ante error."""
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")

    argumentos = _construir_parser().parse_args(list(argv) if argv is not None else None)
    try:
        reporte = ejecutar_pipeline(
            ruta_derivaciones=argumentos.derivaciones,
            ruta_etiquetas=argumentos.etiquetas,
            directorio_config=argumentos.configuracion,
            ruta_salida_csv=argumentos.salida_csv,
            ruta_reporte_json=argumentos.reporte_json,
            proveedor_override=argumentos.proveedor,
            mostrar_progreso=not argumentos.sin_progreso,
        )
    except (OSError, ErrorConfiguracion, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    ms = reporte.metricas_sistema
    mb = reporte.metricas_baseline
    print(
        f"Procesadas: {reporte.total_derivaciones_procesadas} | "
        f"Evaluadas: {reporte.total_evaluadas_etiquetadas} | "
        f"Fugas PII salida: {reporte.fugas_pii_en_salida} | "
        f"Fallbacks: {reporte.fallbacks_activados}"
    )
    print(
        f"Sistema ({reporte.costos.proveedor}/{reporte.costos.modelo}) -> "
        f"Acc esp: {ms.exactitud_especialidad:.2%}, Acc urg: {ms.exactitud_urgencia:.2%}, "
        f"Urg->Reg: {ms.errores_criticos_urgente_como_regular}, "
        f"Rev. humana: {ms.derivaciones_revision_humana}"
    )
    print(
        f"Baseline reglas -> "
        f"Acc esp: {mb.exactitud_especialidad:.2%}, Acc urg: {mb.exactitud_urgencia:.2%}, "
        f"Urg->Reg: {mb.errores_criticos_urgente_como_regular}"
    )
    print(
        f"Costo estimado total: US$ {reporte.costos.costo_total_usd:.6f} "
        f"(promedio/derivación: US$ {reporte.costos.costo_promedio_por_derivacion_usd:.6f})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
