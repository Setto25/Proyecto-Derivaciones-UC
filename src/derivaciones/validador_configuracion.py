"""Cargador y validador fail-fast de la configuración externa en YAML."""

from __future__ import annotations

from pathlib import Path
from typing import Any, TypeVar

import yaml
from pydantic import BaseModel, ValidationError

from derivaciones.modelos import (
    ConfiguracionEspecialidades,
    ConfiguracionLLM,
    ConfiguracionPrivacidad,
    ConfiguracionSistema,
    ConfiguracionUrgencias,
)

# Lista fija de configuraciones externas requeridas al iniciar la aplicación.
ARCHIVOS_CONFIGURACION: tuple[str, ...] = (
    "privacidad.yaml",
    "especialidades.yaml",
    "urgencias.yaml",
    "llm.yaml",
)


class ErrorConfiguracion(ValueError):
    """Representa un error de lectura o validación en los archivos YAML de configuración."""


def cargar_yaml(ruta: Path) -> dict[str, Any]:
    """Lee un archivo YAML en UTF-8 y verifica que su raíz sea un mapeo válido."""
    # Comprueba existencia antes de abrir para entregar un error específico de archivo faltante.
    if not ruta.is_file():
        raise ErrorConfiguracion(f"No se encontró el archivo de configuración: {ruta.name}")
    try:
        contenido = ruta.read_text(encoding="utf-8")
        # Usa safe_load para evitar ejecución de etiquetas arbitrarias al leer YAML.
        datos: object = yaml.safe_load(contenido)
    except OSError as error:
        raise ErrorConfiguracion(f"No se pudo leer {ruta.name}: {error}") from error
    except yaml.YAMLError as error:
        raise ErrorConfiguracion(f"Sintaxis YAML inválida en {ruta.name}: {error}") from error
    # Rechaza YAML vacíos, listas o escalares en la raíz para garantizar estructura clave-valor.
    if not isinstance(datos, dict):
        raise ErrorConfiguracion(f"El archivo {ruta.name} debe contener un objeto YAML en su raíz")
    return dict(datos)


TModelo = TypeVar("TModelo", bound=BaseModel)


def _validar_modelo(
    modelo: type[TModelo],
    datos: dict[str, Any],
    nombre_archivo: str,
) -> TModelo:
    """Instancia un modelo Pydantic y convierte errores de esquema en ErrorConfiguracion."""
    try:
        return modelo.model_validate(datos)
    except ValidationError as error:
        # Traduce fallos de esquema a ErrorConfiguracion citando solo el archivo afectado.
        raise ErrorConfiguracion(f"Configuración inválida en {nombre_archivo}: {error}") from error


def cargar_configuracion(directorio_configuracion: Path) -> ConfiguracionSistema:
    """Carga y valida los cuatro archivos YAML requeridos antes de iniciar el pipeline."""
    # Falla de inmediato si la carpeta de configuración no existe antes de procesar datos.
    if not directorio_configuracion.is_dir():
        raise ErrorConfiguracion(
            f"El directorio de configuración no existe: {directorio_configuracion}"
        )

    # Valida cada archivo por separado para aislar errores en privacidad, catálogos o LLM.

    privacidad = _validar_modelo(
        ConfiguracionPrivacidad,
        cargar_yaml(directorio_configuracion / "privacidad.yaml"),
        "privacidad.yaml",
    )
    especialidades = _validar_modelo(
        ConfiguracionEspecialidades,
        cargar_yaml(directorio_configuracion / "especialidades.yaml"),
        "especialidades.yaml",
    )
    urgencias = _validar_modelo(
        ConfiguracionUrgencias,
        cargar_yaml(directorio_configuracion / "urgencias.yaml"),
        "urgencias.yaml",
    )
    llm = _validar_modelo(
        ConfiguracionLLM,
        cargar_yaml(directorio_configuracion / "llm.yaml"),
        "llm.yaml",
    )

    return ConfiguracionSistema(
        privacidad=privacidad,
        especialidades=especialidades,
        urgencias=urgencias,
        llm=llm,
    )
