"""Selecciona mínimos verificables según las capacidades observadas y declaradas."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable


CAPACIDADES: dict[str, frozenset[str]] = {
    "web-publica": frozenset({"lint", "build", "tipos"}),
    "datos-persistentes": frozenset({"schema", "migraciones", "integracion"}),
    "tienda": frozenset({"integracion", "seguridad", "schema", "migraciones"}),
    "cuenta": frozenset({"integracion", "seguridad", "e2e"}),
    "operador": frozenset({"integracion", "seguridad", "e2e"}),
    "pagos": frozenset({"integracion", "seguridad"}),
    "correo": frozenset({"integracion", "seguridad"}),
    "publicacion": frozenset({"dependencias", "compatibilidad", "reproducibilidad", "seguridad", "externas"}),
}
AMBITOS: frozenset[str] = frozenset({"local", "integracion-controlada", "sandbox-real", "publicacion"})
TIPOS_PRUEBAS: frozenset[str] = frozenset({"unitarias", "integracion", "e2e", "seguridad"})


def observar_capacidades(modulo: Path, paquete: dict[str, object]) -> set[str]:
    """Reconoce señales acotadas sin recorrer dependencias ni otros módulos."""
    dependencias: set[str] = set()
    for clave in ("dependencies", "devDependencies"):
        grupo = paquete.get(clave)
        if isinstance(grupo, dict):
            dependencias.update(str(nombre) for nombre in grupo)
    capacidades: set[str] = set()
    if "next" in dependencias:
        capacidades.add("web-publica")
        for aplicacion in (modulo / "src" / "app", modulo / "app"):
            for carpeta, capacidad in (("cuenta", "cuenta"), ("panel", "operador"), ("checkout", "tienda"), ("api/pagos", "pagos")):
                if (aplicacion / carpeta).is_dir():
                    capacidades.add(capacidad)
        if dependencias & {"pg", "@prisma/client", "postgres", "mysql2"}:
            capacidades.add("datos-persistentes")
    return capacidades


def puertas_faltantes(capacidades: Iterable[str], tipos: set[str], ambito: str = "local") -> list[str]:
    """Exige mínimos acumulativos sin aceptar puertas opcionales como cobertura."""
    conjunto = set(capacidades)
    desconocidas = conjunto - set(CAPACIDADES)
    if desconocidas:
        raise ValueError("Capacidades desconocidas: " + ", ".join(sorted(desconocidas)))
    if ambito not in AMBITOS:
        raise ValueError("Ámbito de validación desconocido: " + ambito)
    requeridos: set[str] = set()
    for capacidad in conjunto:
        requeridos.update(CAPACIDADES[capacidad])
    if conjunto and ambito in {"sandbox-real", "publicacion"}:
        requeridos.add("externas")
    faltantes = sorted(requeridos - tipos)
    if conjunto and not tipos.intersection(TIPOS_PRUEBAS):
        faltantes.append("pruebas")
    return faltantes
