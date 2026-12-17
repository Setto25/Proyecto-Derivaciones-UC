"""Pruebas unitarias para los modelos de dominio y configuración."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from derivaciones.modelos import (
    COLUMNAS_SALIDA_CSV,
    ConfiguracionEspecialidades,
    ConfiguracionSistema,
    DefinicionEspecialidad,
    DerivacionEntrada,
    PropuestaClasificacion,
    RegistroSalidaCSV,
)
from derivaciones.validador_configuracion import cargar_configuracion


def test_registro_salida_csv_valido_y_exportacion() -> None:
    """Verifica la creación de una fila válida y su exportación a las 5 columnas oficiales."""
    registro = RegistroSalidaCSV(
        derivacion_id="DER-006",
        especialidad="Gastroenterología",
        urgencia="Urgente",
        explicacion="Presenta vómitos con sangre y dolor abdominal intenso desde anoche.",
        confianza=0.95,
    )

    fila = registro.a_diccionario_csv()

    assert tuple(fila.keys()) == COLUMNAS_SALIDA_CSV
    assert fila == {
        "derivacion_id": "DER-006",
        "especialidad": "Gastroenterología",
        "urgencia": "Urgente",
        "explicacion": "Presenta vómitos con sangre y dolor abdominal intenso desde anoche.",
        "confianza": "0.95",
    }


def test_registro_salida_csv_rechaza_explicacion_mayor_a_30_palabras() -> None:
    """Verifica que una explicación de 31 palabras falle y una de 30 palabras sea aceptada."""
    # Genera textos límite de exactamente 30 y 31 palabras para comprobar la frontera oficial.
    texto_30 = " ".join(f"palabra{i}" for i in range(1, 31))
    texto_31 = " ".join(f"palabra{i}" for i in range(1, 32))

    registro_valido = RegistroSalidaCSV(
        derivacion_id="DER-001",
        especialidad="Cardiología",
        urgencia="Regular",
        explicacion=texto_30,
        confianza=0.88,
    )
    assert len(registro_valido.explicacion.split()) == 30

    with pytest.raises(ValidationError):
        RegistroSalidaCSV(
            derivacion_id="DER-001",
            especialidad="Cardiología",
            urgencia="Regular",
            explicacion=texto_31,
            confianza=0.88,
        )


@pytest.mark.parametrize(
    ("explicacion", "confianza"),
    [
        ("", 0.8),
        ("   ", 0.8),
        ("Control anual estable.", -0.01),
        ("Control anual estable.", 1.01),
    ],
)
def test_registro_salida_csv_rechaza_explicacion_vacia_y_confianza_fuera_de_rango(
    explicacion: str,
    confianza: float,
) -> None:
    """Verifica el rechazo de explicaciones vacías o confianzas fuera de [0.0, 1.0]."""
    with pytest.raises(ValidationError):
        RegistroSalidaCSV(
            derivacion_id="DER-004",
            especialidad="Traumatología",
            urgencia="Regular",
            explicacion=explicacion,
            confianza=confianza,
        )


def test_validar_categorias_contra_catalogo_dinamico() -> None:
    """Verifica la validación dinámica contra las categorías cargadas desde YAML."""
    config_base = cargar_configuracion(Path("configuracion"))

    # Extiende en memoria el catálogo YAML para comprobar que el modelo no usa listas fijas.
    nueva_especialidad = DefinicionEspecialidad(
        nombre="Neurología",
        descripcion="Patología neurológica agregada por configuración.",
        prioridad_baseline=7,
        senales_explicitas_baseline=["derivar a neurología"],
        palabras_clave_baseline=["migraña"],
    )
    especialidades_ampliadas = ConfiguracionEspecialidades(
        version=config_base.especialidades.version,
        especialidad_por_defecto=config_base.especialidades.especialidad_por_defecto,
        especialidades=[*config_base.especialidades.especialidades, nueva_especialidad],
    )
    config_ampliada = ConfiguracionSistema(
        privacidad=config_base.privacidad,
        especialidades=especialidades_ampliadas,
        urgencias=config_base.urgencias,
        llm=config_base.llm,
    )

    registro_dinamico = RegistroSalidaCSV(
        derivacion_id="DER-099",
        especialidad="Neurología",
        urgencia="Preferente",
        explicacion="Cefalea progresiva con derivación a neurología.",
        confianza=0.85,
    )
    registro_dinamico.validar_contra_configuracion(config_ampliada)

    # Comprueba que las categorías no incluidas en el catálogo base fallen explícitamente.
    registro_esp_invalida = RegistroSalidaCSV(
        derivacion_id="DER-099",
        especialidad="Oftalmología",
        urgencia="Regular",
        explicacion="Control de miopía sin síntomas agudos.",
        confianza=0.90,
    )
    with pytest.raises(ValueError, match="Especialidad"):
        registro_esp_invalida.validar_contra_configuracion(config_base)

    registro_urg_invalida = RegistroSalidaCSV(
        derivacion_id="DER-099",
        especialidad="Otra",
        urgencia="Crítica",
        explicacion="Control de rutina en atención primaria.",
        confianza=0.90,
    )
    with pytest.raises(ValueError, match="Urgencia"):
        registro_urg_invalida.validar_contra_configuracion(config_base)


def test_derivacion_entrada_y_propuesta_clasificacion() -> None:
    """Verifica el contrato de entrada, limpieza de espacios y trazabilidad de propuestas."""
    entrada = DerivacionEntrada(
        derivacion_id="  DER-015  ",
        texto="  Fractura expuesta de tibia tras caída.  ",
        edad_rango=" 40-64 ",
    )
    assert entrada.derivacion_id == "DER-015"
    assert entrada.texto == "Fractura expuesta de tibia tras caída."
    assert entrada.edad_rango == "40-64"

    propuesta = PropuestaClasificacion(
        derivacion_id="DER-015",
        especialidad="Traumatología",
        urgencia="Revisión humana",
        explicacion="Derivada a revisión por baja confianza.",
        confianza=0.55,
        origen="capa_seguridad",
        es_respaldo=False,
        motivo_revision="Confianza inferior al umbral configurado.",
        tokens_entrada=120,
        tokens_salida=45,
    )
    assert propuesta.motivo_revision == "Confianza inferior al umbral configurado."
    assert propuesta.tokens_entrada == 120
    assert propuesta.tokens_salida == 45

    with pytest.raises(ValidationError):
        DerivacionEntrada(derivacion_id="   ", texto="Texto clínico válido.")
