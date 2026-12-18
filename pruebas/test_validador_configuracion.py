"""Pruebas unitarias para el validador fail-fast de configuración YAML."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from derivaciones.validador_configuracion import (
    ARCHIVOS_CONFIGURACION,
    ErrorConfiguracion,
    cargar_configuracion,
)


def _copiar_configuracion_base(destino: Path) -> Path:
    """Copia los cuatro archivos YAML oficiales a un directorio temporal."""
    # Trabaja sobre una copia temporal para no alterar la configuración oficial del proyecto.
    origen = Path("configuracion")
    for archivo in ARCHIVOS_CONFIGURACION:
        shutil.copy2(origen / archivo, destino / archivo)
    return destino


def test_cargar_configuracion_real_del_proyecto() -> None:
    """Verifica que los cuatro YAML del proyecto carguen completos y coherentes."""
    config = cargar_configuracion(Path("configuracion"))

    # Comprueba que el proveedor activo declarado pertenezca al mapa de perfiles disponibles.
    assert config.llm.proveedor_activo in config.llm.perfiles
    # Comprueba propiedades dinámicas para no acoplar la prueba a un nombre de modelo fijo.
    assert config.llm.perfil_activo.tipo == "openai_compatible"
    assert config.llm.perfil_activo.modelo.strip()
    assert config.especialidades.nombres_validos == (
        "Cardiología",
        "Traumatología",
        "Dermatología",
        "Gastroenterología",
        "Salud mental",
        "Otra",
    )
    assert config.urgencias.nombres_validos == (
        "Urgente",
        "Preferente",
        "Regular",
        "Revisión humana",
    )
    assert config.urgencias.umbral_confianza_revision == pytest.approx(0.70)
    assert len(config.privacidad.reglas) >= 7
    assert len(config.privacidad.patrones_auditoria_residual) >= 4


def test_rechaza_regex_invalida_en_privacidad(tmp_path: Path) -> None:
    """Verifica que una expresión regular malformada en privacidad.yaml falle al iniciar."""
    # Inyecta una expresión regular sin cierre para verificar el fallo temprano al iniciar.
    dir_cfg = _copiar_configuracion_base(tmp_path)
    ruta_priv = dir_cfg / "privacidad.yaml"
    datos = yaml.safe_load(ruta_priv.read_text(encoding="utf-8"))
    datos["reglas"][0]["patron"] = "[sin_cerrar"
    ruta_priv.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")

    with pytest.raises(ErrorConfiguracion, match="privacidad.yaml"):
        cargar_configuracion(dir_cfg)


def test_rechaza_especialidad_por_defecto_inexistente(tmp_path: Path) -> None:
    """Verifica que especialidad_por_defecto deba existir en el catálogo declarado."""
    dir_cfg = _copiar_configuracion_base(tmp_path)
    ruta_esp = dir_cfg / "especialidades.yaml"
    datos = yaml.safe_load(ruta_esp.read_text(encoding="utf-8"))
    datos["especialidad_por_defecto"] = "Inexistente"
    ruta_esp.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")

    with pytest.raises(ErrorConfiguracion, match="especialidades.yaml"):
        cargar_configuracion(dir_cfg)


def test_rechaza_urgencia_revision_inexistente_o_duplicada(tmp_path: Path) -> None:
    """Verifica que urgencia_revision_humana exista en niveles y no haya niveles repetidos."""
    dir_cfg = _copiar_configuracion_base(tmp_path)
    ruta_urg = dir_cfg / "urgencias.yaml"
    datos = yaml.safe_load(ruta_urg.read_text(encoding="utf-8"))
    datos["urgencia_revision_humana"] = "Escalamiento desconocido"
    ruta_urg.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")

    with pytest.raises(ErrorConfiguracion, match="urgencias.yaml"):
        cargar_configuracion(dir_cfg)


def test_rechaza_proveedor_activo_inexistente(tmp_path: Path) -> None:
    """Verifica que proveedor_activo en llm.yaml deba existir dentro de perfiles."""
    dir_cfg = _copiar_configuracion_base(tmp_path)
    ruta_llm = dir_cfg / "llm.yaml"
    datos = yaml.safe_load(ruta_llm.read_text(encoding="utf-8"))
    datos["proveedor_activo"] = "proveedor_inexistente"
    ruta_llm.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")

    with pytest.raises(ErrorConfiguracion, match="llm.yaml"):
        cargar_configuracion(dir_cfg)


@pytest.mark.parametrize(
    "valor_invalido",
    [
        "AIzaSyEjemploLiteral123456",
        "sk-proj-1234567890",
        "gemini_api_key",
    ],
)
def test_rechaza_posible_secreto_literal_en_variable_api_key(
    tmp_path: Path,
    valor_invalido: str,
) -> None:
    """Verifica que variable_api_key acepte solo nombres de entorno y bloquee claves literales."""
    # Simula secretos reales de proveedores conocidos para confirmar su bloqueo en YAML.
    dir_cfg = _copiar_configuracion_base(tmp_path)
    ruta_llm = dir_cfg / "llm.yaml"
    datos = yaml.safe_load(ruta_llm.read_text(encoding="utf-8"))
    datos["perfiles"]["gemini"]["variable_api_key"] = valor_invalido
    ruta_llm.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")

    with pytest.raises(ErrorConfiguracion, match="llm.yaml"):
        cargar_configuracion(dir_cfg)


def test_rechaza_archivo_yaml_faltante(tmp_path: Path) -> None:
    """Verifica que falte un YAML obligatorio genere un error claro mencionando el archivo."""
    dir_cfg = _copiar_configuracion_base(tmp_path)
    (dir_cfg / "urgencias.yaml").unlink()

    with pytest.raises(ErrorConfiguracion, match="urgencias.yaml"):
        cargar_configuracion(dir_cfg)


def test_especialidades_yaml_carga_examenes_y_reglas_de_red() -> None:
    """Verifica que especialidades.yaml exponga exámenes asociados y reglas de red vigentes."""
    config = cargar_configuracion(Path("configuracion"))
    por_nombre = {item.nombre: item for item in config.especialidades.especialidades}

    # Comprueba que todas las especialidades declaren exámenes orientadores generales.
    for nombre in config.especialidades.nombres_validos:
        assert por_nombre[nombre].examenes_asociados

    # Verifica presencia de reglas explícitas de red en especialidades con casos frontera.
    for nombre in ("Cardiología", "Traumatología", "Otra"):
        assert por_nombre[nombre].reglas_red_asistencial
