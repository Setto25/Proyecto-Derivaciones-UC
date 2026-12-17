"""Validador de respuestas del clasificador contra catálogos YAML y cita textual."""

from __future__ import annotations

import re

from derivaciones.modelos import (
    ConfiguracionEspecialidades,
    ConfiguracionUrgencias,
    ModeloEstricto,
    PropuestaClasificacion,
)

# Extrae palabras alfanuméricas de al menos 4 caracteres o cifras clínicas con barra/unidades.
PATRON_TERMINOS_CLINICOS = re.compile(r"\b\d+/\d+\b|\b[a-záéíóúñ]{4,}\b", re.IGNORECASE)

# Excluye palabras funcionales frecuentes que no acreditan cita de datos clínicos del texto.
PALABRAS_VACIAS: frozenset[str] = frozenset(
    {
        "para",
        "desde",
        "hace",
        "esta",
        "este",
        "estos",
        "estas",
        "como",
        "pero",
        "solo",
        "entre",
        "sobre",
        "tras",
        "hacia",
        "segun",
        "según",
        "tiene",
        "refiere",
        "presenta",
        "lleva",
        "cada",
        "unos",
        "unas",
        "todo",
        "toda",
        "todos",
        "todas",
        "control",
        "paciente",
        "derivacion",
        "derivación",
        "evaluacion",
        "evaluación",
        "consulta",
        "atencion",
        "atención",
        "primaria",
        "centro",
        "salud",
        "familiar",
    }
)


class ResultadoValidacionRespuesta(ModeloEstricto):
    """Resume el resultado de validar categorías, extensión y cita textual de una propuesta."""

    es_valida: bool
    motivos_error: tuple[str, ...] = ()


class ValidadorRespuesta:
    """Verifica que toda propuesta respete las listas YAML, longitud y evidencia del texto."""

    def __init__(
        self,
        especialidades: ConfiguracionEspecialidades,
        urgencias: ConfiguracionUrgencias,
    ) -> None:
        """Almacena los catálogos vigentes desde YAML para validar propuestas dinámicamente."""
        self._especialidades = especialidades
        self._urgencias = urgencias

    def validar(
        self,
        propuesta: PropuestaClasificacion,
        texto_anonimizado: str,
    ) -> ResultadoValidacionRespuesta:
        """Comprueba especialidad, urgencia, límite de palabras y cita textual del caso."""
        errores: list[str] = []

        if propuesta.especialidad not in self._especialidades.nombres_validos:
            errores.append(
                f"La especialidad '{propuesta.especialidad}' no pertenece al catálogo YAML."
            )

        if propuesta.urgencia not in self._urgencias.nombres_validos:
            errores.append(
                f"La urgencia '{propuesta.urgencia}' no pertenece al catálogo YAML."
            )

        palabras_explicacion = propuesta.explicacion.split()
        max_palabras = self._urgencias.max_palabras_explicacion
        if not palabras_explicacion:
            errores.append("La explicación no puede quedar vacía.")
        elif len(palabras_explicacion) > max_palabras:
            errores.append(
                f"La explicación supera el límite de {max_palabras} palabras "
                f"({len(palabras_explicacion)})."
            )

        if not self._contiene_cita_textual(propuesta.explicacion, texto_anonimizado):
            errores.append("La explicación no incluye una cita de datos del texto de derivación.")

        return ResultadoValidacionRespuesta(
            es_valida=not errores,
            motivos_error=tuple(errores),
        )

    def _contiene_cita_textual(self, explicacion: str, texto_anonimizado: str) -> bool:
        """Comprueba que la explicación comparta al menos un término clínico significativo."""
        terminos_texto = self._extraer_terminos(texto_anonimizado)
        terminos_explicacion = self._extraer_terminos(explicacion)
        return bool(terminos_texto & terminos_explicacion)

    def _extraer_terminos(self, texto: str) -> set[str]:
        """Normaliza términos relevantes excluyendo conectores y frases de relleno."""
        encontrados = {
            coincidencia.lower() for coincidencia in PATRON_TERMINOS_CLINICOS.findall(texto)
        }
        return encontrados - PALABRAS_VACIAS
