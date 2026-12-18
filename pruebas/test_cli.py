"""Pruebas de integración para el CLI reproducible y exportación de salida.csv."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from derivaciones.cli import ejecutar_pipeline, exportar_salida_csv, main
from derivaciones.modelos import COLUMNAS_SALIDA_CSV, PropuestaClasificacion, RegistroSalidaCSV
from derivaciones.orquestador import ResultadoDerivacion


def test_exportar_salida_csv_genera_5_columnas_oficiales(tmp_path: Path) -> None:
    """Verifica el encabezado exacto de formato_salida.md y persistencia UTF-8 de filas."""
    destino = tmp_path / "salida.csv"
    resultados = [
        ResultadoDerivacion(
            registro_csv=RegistroSalidaCSV(
                derivacion_id="DER-006",
                especialidad="Gastroenterología",
                urgencia="Urgente",
                explicacion="Vómitos con sangre y dolor abdominal intenso desde anoche.",
                confianza=0.95,
            ),
            propuesta_final=PropuestaClasificacion(
                derivacion_id="DER-006",
                especialidad="Gastroenterología",
                urgencia="Urgente",
                explicacion="Vómitos con sangre y dolor abdominal intenso desde anoche.",
                confianza=0.95,
                origen="llm",
            ),
        )
    ]

    exportar_salida_csv(resultados, destino)

    with destino.open(encoding="utf-8", newline="") as archivo:
        lector = csv.DictReader(archivo)
        assert tuple(lector.fieldnames or ()) == COLUMNAS_SALIDA_CSV
        filas = list(lector)
    assert len(filas) == 1
    assert filas[0]["derivacion_id"] == "DER-006"
    assert filas[0]["especialidad"] == "Gastroenterología"
    assert filas[0]["urgencia"] == "Urgente"
    assert filas[0]["confianza"] == "0.95"


def test_ejecutar_pipeline_genera_120_filas_y_reporte_json(tmp_path: Path) -> None:
    """Verifica ejecución completa sobre las 120 derivaciones sin fugas y reporte válido."""
    ruta_csv = tmp_path / "salida.csv"
    ruta_reporte = tmp_path / "reporte_evaluacion.json"

    reporte = ejecutar_pipeline(
        ruta_derivaciones=Path("documentos UC") / "derivaciones.csv",
        ruta_etiquetas=Path("documentos UC") / "etiquetas.csv",
        directorio_config=Path("configuracion"),
        ruta_salida_csv=ruta_csv,
        ruta_reporte_json=ruta_reporte,
        proveedor_override="simulado",
    )

    assert reporte.total_derivaciones_procesadas == 120
    assert ruta_csv.is_file()
    assert ruta_reporte.is_file()

    with ruta_csv.open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))

    assert len(filas) == 120
    assert filas[0]["derivacion_id"] == "DER-001"
    assert filas[-1]["derivacion_id"] == "DER-120"

    # Comprueba cero fugas de PII y límite de 30 palabras en todas las filas exportadas.
    prohibidos = ("@", "+56", "11.056.776-7", "17.280.963-7", "Catalina Muñoz", "Valentina Soto")
    for fila in filas:
        assert 1 <= len(fila["explicacion"].split()) <= 30
        for fragmento in prohibidos:
            assert fragmento not in fila["explicacion"]

    datos_reporte = json.loads(ruta_reporte.read_text(encoding="utf-8"))
    assert "metricas_sistema" in datos_reporte
    assert "metricas_baseline" in datos_reporte
    assert "costos" in datos_reporte

    # Comprueba que también se genere el informe legible en Markdown junto al JSON.
    ruta_reporte_md = ruta_reporte.with_suffix(".md")
    assert ruta_reporte_md.is_file()
    contenido_md = ruta_reporte_md.read_text(encoding="utf-8")
    assert "## Comparativa de desempeño" in contenido_md
    assert "## Auditoría de confianza objetiva" in contenido_md


def test_cli_main_con_proveedor_simulado_retorna_codigo_cero(tmp_path: Path) -> None:
    """Verifica que el punto de entrada CLI ejecute el pipeline y retorne código 0."""
    ruta_csv = tmp_path / "salida.csv"
    ruta_reporte = tmp_path / "reporte.json"

    codigo = main(
        [
            "--proveedor",
            "simulado",
            "--salida-csv",
            str(ruta_csv),
            "--reporte-json",
            str(ruta_reporte),
        ]
    )

    assert codigo == 0
    assert ruta_csv.is_file()
    assert ruta_reporte.is_file()


def test_cli_main_con_proveedor_invalido_retorna_codigo_error(tmp_path: Path) -> None:
    """Verifica que un proveedor desconocido devuelva un código de salida distinto de cero."""
    ruta_csv = tmp_path / "salida.csv"
    ruta_reporte = tmp_path / "reporte.json"

    codigo = main(
        [
            "--proveedor",
            "inexistente",
            "--salida-csv",
            str(ruta_csv),
            "--reporte-json",
            str(ruta_reporte),
        ]
    )

    assert codigo != 0


def test_cli_muestra_indicador_de_avance_sin_pii(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verifica el avance por derivación en consola sin exponer PII y el flag --sin-progreso."""
    ruta_csv = tmp_path / "salida.csv"
    ruta_reporte = tmp_path / "reporte.json"

    codigo = main(
        [
            "--proveedor",
            "simulado",
            "--salida-csv",
            str(ruta_csv),
            "--reporte-json",
            str(ruta_reporte),
        ]
    )
    salida_con_progreso = capsys.readouterr().out

    assert codigo == 0
    assert "[  1/120] DER-001" in salida_con_progreso
    assert "[120/120] DER-120" in salida_con_progreso
    # Confirma que las líneas de progreso nunca imprimen nombres, RUT ni correos.
    for secreto in ("Catalina", "11.056.776-7", "isidora.93"):
        assert secreto not in salida_con_progreso

    codigo_silencio = main(
        [
            "--proveedor",
            "simulado",
            "--salida-csv",
            str(ruta_csv),
            "--reporte-json",
            str(ruta_reporte),
            "--sin-progreso",
        ]
    )
    salida_sin_progreso = capsys.readouterr().out

    assert codigo_silencio == 0
    assert "[  1/120]" not in salida_sin_progreso
