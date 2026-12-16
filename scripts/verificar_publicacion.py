#!/usr/bin/env python3
"""Valida evidencia externa sin convertir simulación local en publicación aprobada."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse

if __package__:
    from .contrato_validacion import cargar_contrato
    from .politica_validacion import CAPACIDADES
else:
    from contrato_validacion import cargar_contrato
    from politica_validacion import CAPACIDADES

def validar_evidencia(raiz: Path, ruta: Path, capacidades: Iterable[str] = ()) -> list[str]:
    """Comprueba ámbito, vigencia y artefactos de una revisión externa."""
    if not ruta.is_file():
        return ["NO_EJECUTADO: falta evidencia externa."]
    datos: object = json.loads(ruta.read_text(encoding="utf-8"))
    if not isinstance(datos, dict) or datos.get("ambito") not in {"sandbox-real", "publicacion"}:
        return ["NO_EJECUTADO: el ámbito local no acredita publicación."]
    origen = urlparse(str(datos.get("origen", "")))
    if origen.scheme != "https" or not origen.hostname or origen.hostname in {"localhost", "127.0.0.1"} or origen.hostname.endswith(".invalid"):
        return ["FALLIDO: requiere el origen HTTPS de la integración externa."]
    casos = datos.get("casos")
    if not isinstance(casos, list):
        return ["NO_EJECUTADO: faltan casos externos."]
    observados: set[str] = set()
    errores: list[str] = []
    for caso in casos:
        if not isinstance(caso, dict):
            errores.append("FALLIDO: caso inválido.")
            continue
        nombre = caso.get("nombre")
        if not isinstance(nombre, str) or nombre in observados:
            errores.append("FALLIDO: caso ausente o duplicado.")
            continue
        observados.add(nombre)
        if caso.get("estado") != "APROBADO" or not caso.get("responsable"):
            errores.append(f"NO_EJECUTADO: {nombre} requiere resultado y responsable.")
        try:
            fecha = datetime.fromisoformat(str(caso.get("fecha", "")).replace("Z", "+00:00"))
            edad = (datetime.now(timezone.utc) - fecha).total_seconds()
            if edad < -300 or edad > 14 * 86400:
                errores.append(f"FALLIDO: evidencia de {nombre} vencida.")
            relativa = Path(str(caso.get("archivo", "")))
            archivo = (raiz / relativa).resolve()
            archivo.relative_to(raiz.resolve())
            if relativa.is_absolute() or not archivo.is_file() or (raiz / relativa).is_symlink():
                raise ValueError("Artefacto externo inválido.")
            digest = hashlib.sha256(archivo.read_bytes()).hexdigest()
            if digest != caso.get("sha256"):
                errores.append(f"FALLIDO: evidencia de {nombre} alterada.")
        except (OSError, ValueError, TypeError):
            errores.append(f"FALLIDO: evidencia de {nombre} ausente o inválida.")
    requeridos: set[str] = {"https"}
    conjunto = set(capacidades)
    if conjunto - set(CAPACIDADES):
        errores.append("FALLIDO: capacidad desconocida.")
    if "correo" in conjunto:
        requeridos.add("correo-real")
    if "pagos" in conjunto:
        requeridos.update({"webhook-real", "pago-sandbox"})
    if "datos-persistentes" in conjunto:
        requeridos.add("restauracion-proveedor")
    errores.extend(f"NO_EJECUTADO: falta {nombre}." for nombre in sorted(requeridos - observados))
    return errores

def main() -> int:
    """Devuelve un bloqueo observable cuando falta evidencia externa."""
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--evidencia", type=Path, default=Path("documentacion/EVIDENCIA_EXTERNA.json"))
    argumentos.add_argument("--capacidad", action="append", choices=sorted(CAPACIDADES), default=[])
    opciones = argumentos.parse_args()
    try:
        capacidades: set[str] = set(opciones.capacidad)
        ruta_contrato = Path.cwd() / "contrato_validacion.json"
        if ruta_contrato.is_file():
            contrato = cargar_contrato(ruta_contrato, Path.cwd())
            for modulo in contrato["modulos"]:
                capacidades.update(modulo["capacidades"])
        errores = validar_evidencia(Path.cwd(), opciones.evidencia, capacidades)
    except (OSError, ValueError) as error:
        print(f"FALLIDO: {error}", file=sys.stderr)
        return 1
    if errores:
        print("\n".join(errores))
        return 2
    print("APROBADO: integridad documental externa; requiere revisión de las pruebas del proveedor.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
