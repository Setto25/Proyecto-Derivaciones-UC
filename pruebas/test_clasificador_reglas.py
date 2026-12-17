"""Pruebas unitarias para el clasificador baseline y modo respaldo por reglas YAML."""

from __future__ import annotations

import shutil
from pathlib import Path

import yaml

from derivaciones.clasificador_reglas import ClasificadorReglas
from derivaciones.validador_configuracion import ARCHIVOS_CONFIGURACION, cargar_configuracion


def _crear_clasificador_base() -> ClasificadorReglas:
    """Construye el clasificador por reglas usando la configuración oficial vigente."""
    # Carga especialidades y urgencias desde YAML como única fuente de verdad.
    config = cargar_configuracion(Path("configuracion"))
    return ClasificadorReglas(config.especialidades, config.urgencias)


def _copiar_configuracion(destino: Path) -> Path:
    """Copia los cuatro YAML oficiales a una carpeta temporal de pruebas."""
    origen = Path("configuracion")
    for archivo in ARCHIVOS_CONFIGURACION:
        shutil.copy2(origen / archivo, destino / archivo)
    return destino


def test_clasifica_urgente_y_especialidad_con_palabras_clave_desde_yaml() -> None:
    """Verifica clasificación directa por palabras clave para una derivación urgente."""
    clasificador = _crear_clasificador_base()
    texto = "Fractura expuesta de tibia tras una caída, con sangrado y deformidad visible."

    propuesta = clasificador.clasificar("DER-015", texto)

    # Confirma especialidad, urgencia y trazabilidad de línea base sin respaldo.
    assert propuesta.derivacion_id == "DER-015"
    assert propuesta.especialidad == "Traumatología"
    assert propuesta.urgencia == "Urgente"
    assert propuesta.origen == "baseline"
    assert propuesta.es_respaldo is False
    assert 0.0 <= propuesta.confianza <= 1.0
    assert 1 <= len(propuesta.explicacion.split()) <= 30
    assert (
        "fractura" in propuesta.explicacion.lower()
        or "sangrado" in propuesta.explicacion.lower()
    )


def test_prioriza_senal_explicita_de_otra_especialidad() -> None:
    """Verifica que derivación explícita a otra especialidad supere coincidencias secundarias."""
    clasificador = _crear_clasificador_base()
    texto = (
        "Bocio que creció en los últimos meses con dificultad leve para tragar; "
        "derivar a endocrinología."
    )

    propuesta = clasificador.clasificar("DER-036", texto)

    # Comprueba que la señal explícita de Otra (prioridad 1) venza a términos digestivos.
    assert propuesta.especialidad == "Otra"
    assert propuesta.urgencia == "Preferente"


def test_modo_respaldo_marca_explicacion_y_respeta_limite_30_palabras() -> None:
    """Verifica que el modo respaldo marque la explicación con el prefijo configurado."""
    config = cargar_configuracion(Path("configuracion"))
    clasificador = ClasificadorReglas(config.especialidades, config.urgencias)
    texto = "Fractura expuesta de tibia tras una caída, con sangrado y deformidad visible."

    propuesta = clasificador.clasificar("DER-015", texto, es_respaldo=True)

    # Valida la marca de respaldo visible y el cumplimiento del límite máximo de palabras.
    assert propuesta.origen == "respaldo"
    assert propuesta.es_respaldo is True
    assert propuesta.explicacion.startswith(config.urgencias.prefijo_respaldo)
    assert len(propuesta.explicacion.split()) <= config.urgencias.max_palabras_explicacion


def test_extensibilidad_especialidad_nueva_en_yaml_sin_tocar_codigo(tmp_path: Path) -> None:
    """Verifica que agregar una especialidad en especialidades.yaml funcione sin cambiar código."""
    dir_cfg = _copiar_configuracion(tmp_path)
    ruta_esp = dir_cfg / "especialidades.yaml"
    datos = yaml.safe_load(ruta_esp.read_text(encoding="utf-8"))

    # Agrega una especialidad nueva solo en el YAML temporal para probar escalabilidad.
    datos["especialidades"].append(
        {
            "nombre": "Neurología",
            "descripcion": "Patología neurológica ambulatoria.",
            "prioridad_baseline": 7,
            "senales_explicitas_baseline": ["derivar a neurología"],
            "palabras_clave_baseline": ["migraña con aura"],
        }
    )
    ruta_esp.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")

    config = cargar_configuracion(dir_cfg)
    clasificador = ClasificadorReglas(config.especialidades, config.urgencias)
    propuesta = clasificador.clasificar(
        "DER-999",
        "Paciente refiere episodios repetidos de migraña con aura desde hace dos meses.",
    )

    assert propuesta.especialidad == "Neurología"


def test_limites_esperados_de_regla_simple_en_negaciones_y_urgentes_sin_palabra_tipica() -> None:
    """Documenta los fallos esperados de la línea base frente a negaciones y urgentes atípicos."""
    clasificador = _crear_clasificador_base()

    # Caso negado: la regla simple dispara Urgente por coincidencia literal de 'dolor de pecho'.
    propuesta_negada = clasificador.clasificar(
        "DER-057",
        "Sin dolor de pecho ni falta de aire; control de rutina por antecedente familiar.",
    )
    assert propuesta_negada.urgencia == "Urgente"

    # Caso urgente sin palabra clave literal: la regla simple no detecta hemorragia y da Regular.
    propuesta_atipica = clasificador.clasificar(
        "DER-027",
        "Deposiciones negras y mareos desde hace dos días; examen reciente con hemoglobina baja.",
    )
    assert propuesta_atipica.urgencia == "Regular"


def test_caso_sin_coincidencias_usa_valores_por_defecto_y_baja_confianza() -> None:
    """Verifica el comportamiento por defecto cuando no hay coincidencias en palabras clave."""
    config = cargar_configuracion(Path("configuracion"))
    clasificador = ClasificadorReglas(config.especialidades, config.urgencias)
    texto = "Control administrativo de antecedentes generales del centro de salud familiar."

    propuesta = clasificador.clasificar("DER-900", texto)

    # Comprueba el uso de defaults configurados y confianza bajo el umbral de revisión humana.
    assert propuesta.especialidad == config.especialidades.especialidad_por_defecto
    assert propuesta.urgencia == config.urgencias.urgencia_por_defecto
    assert propuesta.confianza < config.urgencias.umbral_confianza_revision
    assert 1 <= len(propuesta.explicacion.split()) <= config.urgencias.max_palabras_explicacion
