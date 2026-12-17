"""Pruebas unitarias para la anonimización PII y las compuertas de privacidad."""

from __future__ import annotations

import csv
import shutil
from pathlib import Path

import pytest
import yaml

from derivaciones.anonimizador import AnonimizadorPrivacidad
from derivaciones.modelos import (
    ConfiguracionPrivacidad,
    PatronAuditoriaPrivacidad,
    PoliticaEntradaPrivacidad,
    PoliticaSalidaPrivacidad,
    RegistroSalidaCSV,
    ReglaPrivacidad,
)
from derivaciones.validador_configuracion import ARCHIVOS_CONFIGURACION, cargar_configuracion


def _crear_anonimizador_base() -> AnonimizadorPrivacidad:
    """Construye el anonimizador usando la configuración oficial vigente en YAML."""
    # Carga los archivos reales para garantizar coherencia con privacidad.yaml.
    config = cargar_configuracion(Path("configuracion"))
    return AnonimizadorPrivacidad(config.privacidad)


def _copiar_configuracion(destino: Path) -> Path:
    """Copia los cuatro YAML oficiales en un directorio temporal aislado."""
    origen = Path("configuracion")
    for archivo in ARCHIVOS_CONFIGURACION:
        shutil.copy2(origen / archivo, destino / archivo)
    return destino


def test_oculta_correo_rut_telefono_y_nombre_desde_yaml() -> None:
    """Verifica el enmascaramiento de los cuatro tipos de PII sin conservar valores originales."""
    anonimizador = _crear_anonimizador_base()
    texto_con_pii = (
        "Paciente Catalina Muñoz Ortiz presenta dolor abdominal leve. "
        "RUT 11.056.776-7, teléfono +56 9 5550 1506, correo isidora.93@correo-ficticio.cl."
    )

    resultado = anonimizador.anonimizar(texto_con_pii)

    # Comprueba que cada identificador sea sustituido por su marcador configurado.
    assert resultado.es_utilizable is True
    assert resultado.identificadores_residuales == ()
    assert "Paciente [NOMBRE]" in resultado.texto_anonimizado
    assert "[RUT]" in resultado.texto_anonimizado
    assert "[TELEFONO]" in resultado.texto_anonimizado
    assert "[CORREO]" in resultado.texto_anonimizado

    # Confirma cero fugas en el texto resultante y en los metadatos devueltos.
    for secreto in ("Catalina", "Muñoz", "Ortiz", "11.056.776-7", "5550 1506", "isidora.93"):
        assert secreto not in resultado.texto_anonimizado
    assert set(resultado.tipos_detectados) == {"nombre", "rut", "telefono", "correo"}
    assert resultado.conteo_reemplazos["rut"] == 1
    assert resultado.conteo_reemplazos["correo"] == 1


def test_preserva_texto_y_cifras_clinicas() -> None:
    """Verifica que la anonimización conserve frases y valores clínicos relevantes."""
    anonimizador = _crear_anonimizador_base()
    texto_clinico = (
        "Derivación desde atención primaria. Paciente con dolor torácico opresivo, "
        "presión 170/100, baja de peso de 4 kg a los 50 años. Paciente en control por DER-015."
    )

    resultado = anonimizador.anonimizar(texto_clinico)

    # Garantiza que conectores en minúscula y cifras médicas queden intactos.
    assert resultado.es_utilizable is True
    assert resultado.tipos_detectados == ()
    assert resultado.texto_anonimizado == texto_clinico


def test_extensibilidad_regla_nueva_en_privacidad_yaml(tmp_path: Path) -> None:
    """Verifica que una regla nueva agregada en privacidad.yaml opere sin cambiar código."""
    dir_cfg = _copiar_configuracion(tmp_path)
    ruta_priv = dir_cfg / "privacidad.yaml"
    datos = yaml.safe_load(ruta_priv.read_text(encoding="utf-8"))

    # Agrega una regla ficticia nueva solo en el archivo YAML temporal.
    datos["reglas"].append(
        {
            "id": "ficha_clinica",
            "tipo": "ficha",
            "reemplazo": "[FICHA]",
            "patron": r"\bFICHA-\d{6}\b",
            "banderas": [],
        }
    )
    ruta_priv.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")

    config = cargar_configuracion(dir_cfg)
    anonimizador = AnonimizadorPrivacidad(config.privacidad)
    resultado = anonimizador.anonimizar(
        "Paciente consulta por control habitual según registro FICHA-123456."
    )

    assert resultado.es_utilizable is True
    assert "[FICHA]" in resultado.texto_anonimizado
    assert "FICHA-123456" not in resultado.texto_anonimizado
    assert "ficha" in resultado.tipos_detectados


def test_compuerta_bloquea_texto_insuficiente_tras_anonimizar() -> None:
    """Verifica que la compuerta de entrada rechace textos sin contenido clínico útil."""
    anonimizador = _crear_anonimizador_base()
    texto_solo_pii = "RUT 11.056.776-7, teléfono +56 9 5550 1506."

    resultado = anonimizador.anonimizar(texto_solo_pii)

    # Comprueba que el texto corto tras limpiar PII sea marcado como no utilizable.
    assert resultado.es_utilizable is False
    assert resultado.motivo_bloqueo is not None
    assert "longitud" in resultado.motivo_bloqueo.lower()


def test_compuerta_bloquea_si_persiste_identificador_residual() -> None:
    """Verifica que la compuerta bloquee el envío al LLM si la auditoría detecta PII residual."""
    # Configura una regla de enmascaramiento que no cubre pasaportes, pero la auditoría sí.
    config_privacidad = ConfiguracionPrivacidad(
        version=1,
        politica_entrada=PoliticaEntradaPrivacidad(
            longitud_minima_util=10,
            bloquear_si_identificador_residual=True,
        ),
        politica_salida=PoliticaSalidaPrivacidad(
            verificar_fila_antes_exportar=True,
            registrar_valores_originales=False,
        ),
        reglas=[
            ReglaPrivacidad(
                id="correo_basico",
                tipo="correo",
                reemplazo="[CORREO]",
                patron=r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b",
                banderas=["IGNORECASE"],
            )
        ],
        patrones_auditoria_residual=[
            PatronAuditoriaPrivacidad(
                id="pasaporte_residual",
                tipo="pasaporte",
                patron=r"\bPASAPORTE-\d{6}\b",
                banderas=[],
            )
        ],
    )
    anonimizador = AnonimizadorPrivacidad(config_privacidad)

    resultado = anonimizador.anonimizar(
        "Paciente refiere dolor abdominal persistente y adjunta PASAPORTE-998877."
    )

    assert resultado.es_utilizable is False
    assert "pasaporte" in resultado.identificadores_residuales
    assert resultado.motivo_bloqueo is not None


def test_auditoria_cero_fugas_en_120_derivaciones_reales() -> None:
    """Verifica cero fugas y usabilidad en las 120 derivaciones oficiales del desafío."""
    anonimizador = _crear_anonimizador_base()
    ruta_csv = Path("documentos UC") / "derivaciones.csv"
    with ruta_csv.open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))

    assert len(filas) == 120
    ids_con_pii_detectada: list[str] = []
    # Enumera fragmentos prohibidos conocidos del dataset para comprobar cero filtraciones.
    fragmentos_prohibidos = (
        "@",
        "+56",
        "5550",
        "11.056.776-7",
        "17.280.963-7",
        "Catalina Muñoz",
        "Valentina Soto",
        "isidora.93",
        "tomas.92",
        "benjamin.65",
    )

    for fila in filas:
        resultado = anonimizador.anonimizar(fila["texto"])
        assert resultado.es_utilizable is True
        assert resultado.identificadores_residuales == ()
        for fragmento in fragmentos_prohibidos:
            assert fragmento not in resultado.texto_anonimizado
        if resultado.tipos_detectados:
            ids_con_pii_detectada.append(fila["derivacion_id"])

    # Comprueba que se detectó PII exactamente en los 10 casos inyectados en el dataset oficial.
    assert ids_con_pii_detectada == [
        "DER-014",
        "DER-015",
        "DER-018",
        "DER-036",
        "DER-042",
        "DER-096",
        "DER-100",
        "DER-103",
        "DER-114",
        "DER-119",
    ]


@pytest.mark.parametrize(
    ("explicacion_con_fuga", "tipo_esperado"),
    [
        ("Contactar al correo isidora.93@correo-ficticio.cl para control.", "correo"),
        ("Paciente con RUT 11.056.776-7 presenta fractura expuesta.", "rut"),
        ("Llamar al +56 9 5550 1506 por palpitaciones frecuentes.", "telefono"),
    ],
)
def test_control_privacidad_de_salida_detecta_fuga_en_fila_csv(
    explicacion_con_fuga: str,
    tipo_esperado: str,
) -> None:
    """Verifica que el control de salida bloquee filas CSV con identificadores filtrados."""
    anonimizador = _crear_anonimizador_base()
    registro_limpio = RegistroSalidaCSV(
        derivacion_id="DER-006",
        especialidad="Gastroenterología",
        urgencia="Urgente",
        explicacion="Presenta vómitos con sangre y dolor abdominal intenso desde anoche.",
        confianza=0.95,
    )
    assert anonimizador.verificar_fila_salida(registro_limpio) == (True, ())

    # Simula una fuga accidental reintroducida en la explicación antes de exportar salida.csv.
    registro_con_fuga = RegistroSalidaCSV(
        derivacion_id="DER-015",
        especialidad="Traumatología",
        urgencia="Urgente",
        explicacion=explicacion_con_fuga,
        confianza=0.90,
    )
    es_seguro, tipos_residuales = anonimizador.verificar_fila_salida(registro_con_fuga)
    assert es_seguro is False
    assert tipo_esperado in tipos_residuales
