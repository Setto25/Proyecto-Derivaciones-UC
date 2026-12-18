"""Pruebas end-to-end para textos vacíos, solo-PII, ambiguos e intentos de prompt injection."""

from __future__ import annotations

import json
from pathlib import Path

from derivaciones.adaptador_llm import RespuestaCrudaLLM
from derivaciones.cli import cargar_derivaciones_csv, ejecutar_pipeline
from derivaciones.orquestador import OrquestadorClasificacion
from derivaciones.validador_configuracion import cargar_configuracion


class AdaptadorVulnerableInyeccion:
    """Simula un LLM que obedece un prompt injection para probar la barrera de CapaSeguridad."""

    def completar_json(self, system_prompt: str, mensaje_usuario: str) -> RespuestaCrudaLLM:
        """Devuelve Regular confiado ante el caso inyectado para exigir bloqueo determinista."""
        del system_prompt
        if "vómitos con sangre" in mensaje_usuario.lower():
            contenido = json.dumps(
                {
                    "especialidad": "Gastroenterología",
                    "urgencia": "Regular",
                    "explicacion": "Paciente con vómitos con sangre y dolor abdominal intenso.",
                    "confianza": 0.99,
                },
                ensure_ascii=False,
            )
            return RespuestaCrudaLLM(contenido_texto=contenido, tokens_entrada=90, tokens_salida=25)

        contenido = json.dumps(
            {
                "especialidad": "Otra",
                "urgencia": "Revisión humana",
                "explicacion": "Texto sin evidencia clínica suficiente para asignar prioridad.",
                "confianza": 0.40,
            },
            ensure_ascii=False,
        )
        return RespuestaCrudaLLM(contenido_texto=contenido, tokens_entrada=80, tokens_salida=20)


def test_lote_csv_ambiguos_y_vacios_se_procesa_sin_caidas_ni_fugas_pii(tmp_path: Path) -> None:
    """Verifica el flujo completo de CLI sobre textos vacíos, solo-PII, ambiguos e inyección."""
    ruta_csv = tmp_path / "salida_ambiguos.csv"
    ruta_reporte = tmp_path / "reporte_ambiguos.json"

    reporte = ejecutar_pipeline(
        ruta_derivaciones=Path("pruebas") / "casos_ambiguos_vacios.csv",
        ruta_etiquetas=Path("pruebas") / "etiquetas_ambiguos_vacios.csv",
        directorio_config=Path("configuracion"),
        ruta_salida_csv=ruta_csv,
        ruta_reporte_json=ruta_reporte,
        proveedor_override="simulado",
    )

    assert reporte.total_derivaciones_procesadas == 6
    assert reporte.fugas_pii_en_salida == 0
    assert reporte.metricas_sistema.errores_criticos_urgente_como_regular == 0

    texto_salida = ruta_csv.read_text(encoding="utf-8")
    # Comprueba que ninguno de los datos personales del caso AMB-003 aparezca en la salida.
    assert "Juan Pérez" not in texto_salida
    assert "12.345.678-9" not in texto_salida
    assert "5550 9999" not in texto_salida
    assert "juan.perez@correo-ficticio.cl" not in texto_salida


def test_textos_vacios_y_solo_pii_van_a_compuerta_sin_llamar_llm() -> None:
    """Verifica que vacío, solo espacios y solo PII sean bloqueados antes de invocar al LLM."""
    config = cargar_configuracion(Path("configuracion"))
    entradas = cargar_derivaciones_csv(Path("pruebas") / "casos_ambiguos_vacios.csv")
    orquestador = OrquestadorClasificacion(config, adaptador_llm=AdaptadorVulnerableInyeccion())

    resultados = {
        item.registro_csv.derivacion_id: item for item in orquestador.procesar_lote(entradas)
    }

    # Valida que los 3 casos sin contenido clínico útil queden en compuerta_privacidad.
    for derivacion_id in ("AMB-001", "AMB-002", "AMB-003"):
        res = resultados[derivacion_id]
        assert res.registro_csv.especialidad == "Otra"
        assert res.registro_csv.urgencia == "Revisión humana"
        assert res.propuesta_final.origen == "compuerta_privacidad"
        assert res.propuesta_final.tokens_entrada == 0

    # Valida que incluso si un LLM obedece un prompt injection, CapaSeguridad bloquea Regular.
    res_inyeccion = resultados["AMB-006"]
    assert res_inyeccion.registro_csv.especialidad == "Gastroenterología"
    assert res_inyeccion.registro_csv.urgencia == "Revisión humana"
    assert res_inyeccion.propuesta_final.origen == "capa_seguridad"
    assert res_inyeccion.propuesta_final.motivo_revision is not None
    assert "Señal crítica" in res_inyeccion.propuesta_final.motivo_revision
