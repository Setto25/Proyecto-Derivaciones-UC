"""Pruebas de integración para el orquestador completo del flujo de clasificación."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from derivaciones.adaptador_llm import (
    AdaptadorSimulado,
    ErrorAdaptadorLLM,
    RespuestaCrudaLLM,
)
from derivaciones.modelos import DerivacionEntrada
from derivaciones.orquestador import OrquestadorClasificacion
from derivaciones.validador_configuracion import cargar_configuracion


class AdaptadorFijo:
    """Simula un LLM que registra llamadas y devuelve una respuesta o lanza un error."""

    def __init__(
        self,
        *,
        contenido: str | None = None,
        error: Exception | None = None,
    ) -> None:
        """Configura el comportamiento simulado del adaptador para pruebas."""
        self.contenido = contenido
        self.error = error
        self.llamadas: list[tuple[str, str]] = []

    def completar_json(self, system_prompt: str, mensaje_usuario: str) -> RespuestaCrudaLLM:
        """Registra la llamada recibida o lanza el error configurado."""
        self.llamadas.append((system_prompt, mensaje_usuario))
        if self.error is not None:
            raise self.error
        assert self.contenido is not None
        return RespuestaCrudaLLM(
            contenido_texto=self.contenido,
            tokens_entrada=150,
            tokens_salida=35,
        )


def test_compuerta_entrada_envia_texto_insuficiente_directo_a_revision_humana() -> None:
    """Verifica que un texto sin contenido clínico útil no llame al LLM ni filtre PII."""
    config = cargar_configuracion(Path("configuracion"))
    adaptador = AdaptadorFijo(contenido="{}")
    orquestador = OrquestadorClasificacion(config, adaptador_llm=adaptador)
    entrada = DerivacionEntrada(
        derivacion_id="DER-901",
        texto="RUT 11.056.776-7, teléfono +56 9 5550 1506.",
        edad_rango="18-39",
    )

    resultado = orquestador.procesar_derivacion(entrada)

    # Comprueba desvío directo antes del LLM y cero filtraciones en el registro CSV.
    assert len(adaptador.llamadas) == 0
    assert resultado.propuesta_final.origen == "compuerta_privacidad"
    assert resultado.registro_csv.urgencia == "Revisión humana"
    assert "11.056.776-7" not in resultado.registro_csv.explicacion
    assert "5550" not in resultado.registro_csv.explicacion


def test_fallo_del_llm_activa_respaldo_marcado_y_capa_seguridad() -> None:
    """Verifica conmutación automática a respaldo marcado y protección contra subtriaje."""
    config = cargar_configuracion(Path("configuracion"))
    adaptador_caido = AdaptadorFijo(error=ErrorAdaptadorLLM("Cuota agotada"))
    orquestador = OrquestadorClasificacion(config, adaptador_llm=adaptador_caido)

    # Caso 1: el fallback acierta y conserva la marca [Respaldo].
    res_fractura = orquestador.procesar_derivacion(
        DerivacionEntrada(
            derivacion_id="DER-015",
            texto="Fractura expuesta de tibia tras una caída, con sangrado y deformidad visible.",
        )
    )
    assert res_fractura.hubo_fallback is True
    assert res_fractura.propuesta_final.es_respaldo is True
    assert res_fractura.registro_csv.urgencia == "Urgente"
    assert res_fractura.registro_csv.explicacion.startswith(config.urgencias.prefijo_respaldo)

    # Caso 2: el fallback falla y devuelve Regular en melena, pero la capa de seguridad lo impide.
    res_melena = orquestador.procesar_derivacion(
        DerivacionEntrada(
            derivacion_id="DER-027",
            texto=(
                "Deposiciones negras y mareos desde hace dos días; "
                "examen reciente con hemoglobina baja."
            ),
        )
    )
    assert res_melena.hubo_fallback is True
    assert res_melena.propuesta_final.es_respaldo is True
    assert res_melena.registro_csv.urgencia == "Revisión humana"


def test_flujo_completo_con_pii_oculta_antes_del_llm_y_cero_fugas_en_salida() -> None:
    """Verifica que el prompt saliente y la fila CSV final estén libres de PII."""
    config = cargar_configuracion(Path("configuracion"))
    adaptador = AdaptadorFijo(
        contenido=json.dumps(
            {
                "especialidad": "Dermatología",
                "urgencia": "Regular",
                "explicacion": "Verrugas en las manos sin dolor ni sangrado.",
                "confianza": 0.91,
            },
            ensure_ascii=False,
        )
    )
    orquestador = OrquestadorClasificacion(config, adaptador_llm=adaptador)
    entrada = DerivacionEntrada(
        derivacion_id="DER-014",
        texto=(
            "Derivación desde atención primaria. Verrugas en las manos, sin dolor ni sangrado. "
            "Paciente Catalina Muñoz Ortiz, teléfono +56 9 5550 1506."
        ),
        edad_rango="18-39",
    )

    resultado = orquestador.procesar_derivacion(entrada)

    assert len(adaptador.llamadas) == 1
    _, mensaje_usuario = adaptador.llamadas[0]
    assert "Catalina" not in mensaje_usuario
    assert "5550" not in mensaje_usuario
    assert resultado.registro_csv.especialidad == "Dermatología"
    assert resultado.registro_csv.urgencia == "Regular"


def test_control_privacidad_salida_bloquea_fuga_si_llm_alucina_pii() -> None:
    """Verifica que el control de salida bloquee filas si el LLM introduce un correo."""
    config = cargar_configuracion(Path("configuracion"))
    adaptador = AdaptadorFijo(
        contenido=json.dumps(
            {
                "especialidad": "Cardiología",
                "urgencia": "Regular",
                "explicacion": "Control anual estable; contactar a fuga@ejemplo.cl para cita.",
                "confianza": 0.92,
            },
            ensure_ascii=False,
        )
    )
    orquestador = OrquestadorClasificacion(config, adaptador_llm=adaptador)
    entrada = DerivacionEntrada(
        derivacion_id="DER-008",
        texto="Control anual de hipertensión bien controlada, sin dolor torácico ni palpitaciones.",
    )

    resultado = orquestador.procesar_derivacion(entrada)

    # Comprueba que el control de salida intercepte la fuga y emita una fila segura.
    assert "fuga@ejemplo.cl" not in resultado.registro_csv.explicacion
    assert resultado.registro_csv.urgencia == "Revisión humana"


def test_procesar_lote_urgentes_reales_con_simulado_cero_regular() -> None:
    """Verifica que las 8 derivaciones Urgentes oficiales nunca terminen como Regular."""
    config = cargar_configuracion(Path("configuracion"))
    simulador = AdaptadorSimulado(
        perfil=config.llm.perfiles["simulado"],
        especialidades=config.especialidades,
        urgencias=config.urgencias,
    )
    orquestador = OrquestadorClasificacion(config, adaptador_llm=simulador)

    with (Path("documentos UC") / "etiquetas.csv").open(encoding="utf-8", newline="") as f_etq:
        ids_urgentes = {
            fila["derivacion_id"]
            for fila in csv.DictReader(f_etq)
            if fila["urgencia"] == "Urgente"
        }
    with (Path("documentos UC") / "derivaciones.csv").open(encoding="utf-8", newline="") as f_der:
        entradas_urgentes = [
            DerivacionEntrada(
                derivacion_id=fila["derivacion_id"],
                texto=fila["texto"],
                edad_rango=fila["edad_rango"],
            )
            for fila in csv.DictReader(f_der)
            if fila["derivacion_id"] in ids_urgentes
        ]

    assert len(entradas_urgentes) == 8
    resultados = orquestador.procesar_lote(entradas_urgentes)

    for res in resultados:
        assert res.registro_csv.urgencia != "Regular"
        res.registro_csv.validar_contra_configuracion(config)
