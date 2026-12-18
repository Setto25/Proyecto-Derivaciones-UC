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
# Tokeniza secuencias continuas para comprobar citas literales contiguas (>=2 palabras).
PATRON_TOKENS_SECUENCIA = re.compile(r"\d+/\d+|[a-záéíóúñ0-9]+", re.IGNORECASE)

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


# Excluye palabras administrativas frecuentes al medir suficiencia clínica del texto.
PALABRAS_ADMINISTRATIVAS: frozenset[str] = PALABRAS_VACIAS | frozenset(
    {
        "persona",
        "prefiere",
        "contactada",
        "coordinar",
        "hora",
        "acepta",
        "horario",
        "tarde",
        "familia",
        "apoyo",
        "cuenta",
        "puede",
        "asistir",
        "cita",
        "entregaron",
        "indicaciones",
        "generales",
        "explicó",
        "explico",
        "motivo",
        "emitida",
        "equipo",
        "toma",
        "habituales",
        "indicación",
        "indicacion",
        "asiste",
        "controles",
        "alergias",
        "conocidas",
        "medicamentos",
        "adjuntan",
        "exámenes",
        "examenes",
        "laboratorio",
        "recientes",
        "otros",
        "hallazgos",
        "relevantes",
        "registran",
        "peso",
        "talla",
        "ficha",
        "vive",
        "jornada",
        "completa",
        "varios",
        "años",
        "anos",
        "solicita",
        "criterios",
        "conversó",
        "converso",
        "especialista",
        "evaluar",
        "quiere",
    }
)


class ResultadoValidacionRespuesta(ModeloEstricto):
    """Resume el resultado de validar categorías, extensión y cita textual de una propuesta."""

    es_valida: bool
    motivos_error: tuple[str, ...] = ()


class ResultadoConfianzaObjetiva(ModeloEstricto):
    """Resume el puntaje unificado de pertinencia clínica y su desglose auditable."""

    puntaje: float
    suficiencia_clinica: float
    pertinencia_especialidad: float
    coherencia_urgencia: float
    razon: str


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

        # Evita hacer eco de valores crudos rechazados del LLM para impedir fugas en reportes.
        if propuesta.especialidad not in self._especialidades.nombres_validos:
            errores.append("La especialidad propuesta no pertenece al catálogo YAML.")

        if propuesta.urgencia not in self._urgencias.nombres_validos:
            errores.append("La urgencia propuesta no pertenece al catálogo YAML.")

        palabras_explicacion = propuesta.explicacion.split()
        max_palabras = self._urgencias.max_palabras_explicacion
        if not palabras_explicacion:
            errores.append("La explicación no puede quedar vacía.")
        elif len(palabras_explicacion) > max_palabras:
            errores.append(
                f"La explicación supera el límite de {max_palabras} palabras "
                f"({len(palabras_explicacion)})."
            )

        if not self._contiene_cita_textual(
            propuesta.explicacion,
            texto_anonimizado,
            exigir_fragmento_contiguo=(propuesta.origen == "llm"),
        ):
            errores.append(
                "La explicación no incluye una cita literal verificable del texto."
            )
        elif not self._conserva_contexto_negacion(propuesta.explicacion, texto_anonimizado):
            errores.append(
                "La explicación omite el contexto de negación de un hallazgo citado del texto."
            )

        return ResultadoValidacionRespuesta(
            es_valida=not errores,
            motivos_error=tuple(errores),
        )

    def calcular_confianza_objetiva(
        self,
        propuesta: PropuestaClasificacion,
        texto_anonimizado: str,
        *,
        hay_senal_critica_no_negada: bool,
    ) -> ResultadoConfianzaObjetiva:
        """Calcula una confianza clínica unificada (0.00-1.00) idéntica para LLM y baseline."""
        texto_limpio = re.sub(r"\[[A-Z0-9_]+\]", " ", texto_anonimizado)
        texto_normalizado = " ".join(texto_limpio.lower().split())

        # Dimensión 1 (0.25): mide suficiencia de términos clínicos reales sin ruido administrativo.
        terminos_clinicos = {
            termino.lower()
            for termino in PATRON_TERMINOS_CLINICOS.findall(texto_limpio)
            if termino.lower() not in PALABRAS_ADMINISTRATIVAS
        }
        if len(terminos_clinicos) >= 3:
            suficiencia = 0.25
            razon_suficiencia = "Evidencia clínica suficiente (0.25)"
        elif len(terminos_clinicos) >= 1:
            suficiencia = 0.15
            razon_suficiencia = "Evidencia clínica breve pero válida (0.15)"
        else:
            suficiencia = 0.0
            razon_suficiencia = "Sin términos clínicos útiles (0.00)"

        # Dimensión 2 (0.40): comprueba respaldo observable de la especialidad en el YAML.
        definicion_esp = next(
            (
                item
                for item in self._especialidades.especialidades
                if item.nombre == propuesta.especialidad
            ),
            None,
        )
        if definicion_esp is not None and any(
            senal.lower() in texto_normalizado
            for senal in definicion_esp.senales_explicitas_baseline
        ):
            pertinencia = 0.40
            razon_pertinencia = "derivación explícita en catálogo (0.40)"
        elif definicion_esp is not None and any(
            termino.lower() in texto_normalizado
            for termino in (
                *definicion_esp.palabras_clave_baseline,
                *definicion_esp.examenes_asociados,
            )
        ):
            pertinencia = 0.35
            razon_pertinencia = "respaldo clínico de especialidad en catálogo (0.35)"
        else:
            pertinencia = 0.0
            razon_pertinencia = "sin respaldo de especialidad en catálogo (0.00)"

        # Dimensión 3 (0.35): evalúa coherencia de la urgencia frente a señales críticas activas.
        urgencia_regular = self._urgencias.urgencia_por_defecto
        urgencia_revision = self._urgencias.urgencia_revision_humana
        if propuesta.urgencia == urgencia_regular and hay_senal_critica_no_negada:
            coherencia = 0.0
            razon_coherencia = "conflicto con señal crítica no negada (0.00)"
        elif propuesta.urgencia == urgencia_revision:
            coherencia = 0.10
            razon_coherencia = "incertidumbre declarada para revisión humana (0.10)"
        else:
            coherencia = 0.35
            razon_coherencia = "urgencia coherente sin señales críticas (0.35)"

        puntaje = round(min(1.0, max(0.0, suficiencia + pertinencia + coherencia)), 2)
        razon = f"{razon_suficiencia} + {razon_pertinencia} + {razon_coherencia}."
        return ResultadoConfianzaObjetiva(
            puntaje=puntaje,
            suficiencia_clinica=suficiencia,
            pertinencia_especialidad=pertinencia,
            coherencia_urgencia=coherencia,
            razon=razon,
        )

    def _contiene_cita_textual(
        self,
        explicacion: str,
        texto_anonimizado: str,
        *,
        exigir_fragmento_contiguo: bool = True,
    ) -> bool:
        """Comprueba cita literal contigua (>=2 palabras) o término relevante en respaldo."""
        terminos_texto = self._extraer_terminos(texto_anonimizado)
        terminos_explicacion = self._extraer_terminos(explicacion)
        if not (terminos_texto & terminos_explicacion):
            return False

        # En modo respaldo por reglas o textos ultra breves permite coincidencia por término único.
        if not exigir_fragmento_contiguo or len(terminos_texto) < 2:
            return True

        tokens_exp = [tok.lower() for tok in PATRON_TOKENS_SECUENCIA.findall(explicacion)]
        texto_secuencia = " ".join(
            tok.lower() for tok in PATRON_TOKENS_SECUENCIA.findall(texto_anonimizado)
        )
        # Exige al menos dos palabras contiguas presentes en el texto con contenido relevante.
        for indice in range(len(tokens_exp) - 1):
            primera = tokens_exp[indice]
            segunda = tokens_exp[indice + 1]
            tiene_termino_relevante = (
                primera in terminos_texto or segunda in terminos_texto
            )
            if tiene_termino_relevante and f"{primera} {segunda}" in texto_secuencia:
                return True
        return False

    def _conserva_contexto_negacion(self, explicacion: str, texto_anonimizado: str) -> bool:
        """Rechaza explicaciones que afirmen un síntoma que solo aparece negado en el caso."""
        texto_norm = " ".join(texto_anonimizado.lower().split())
        exp_norm = " ".join(explicacion.lower().split())
        terminos_clinicos_exp = {
            termino.lower()
            for termino in PATRON_TERMINOS_CLINICOS.findall(exp_norm)
            if termino.lower() not in PALABRAS_ADMINISTRATIVAS
        }
        for termino in terminos_clinicos_exp:
            if self._aparece_solo_negado(texto_norm, termino) and self._aparece_afirmado(
                exp_norm, termino
            ):
                return False
        return True

    def _aparece_afirmado(self, texto_norm: str, termino: str) -> bool:
        """Comprueba si existe alguna mención del término sin marcador de negación previo."""
        indice = texto_norm.find(termino)
        while indice != -1:
            if not self._clausula_negada_antes(texto_norm, indice):
                return True
            indice = texto_norm.find(termino, indice + len(termino))
        return False

    def _aparece_solo_negado(self, texto_norm: str, termino: str) -> bool:
        """Determina si el término aparece en el texto exclusivamente bajo una negación."""
        return (termino in texto_norm) and (not self._aparece_afirmado(texto_norm, termino))

    def _clausula_negada_antes(self, texto_norm: str, posicion: int) -> bool:
        """Verifica marcadores de negación de urgencias.yaml dentro de la misma cláusula."""
        limites = [texto_norm.rfind(sep, 0, posicion) for sep in (".", ";", ",")]
        inicio = max(limites) + 1
        segmento_previo = texto_norm[inicio:posicion]
        return any(
            marcador.lower() in segmento_previo
            for marcador in self._urgencias.marcadores_negacion
        )

    def _extraer_terminos(self, texto: str) -> set[str]:
        """Normaliza términos relevantes excluyendo conectores y frases de relleno."""
        encontrados = {
            coincidencia.lower() for coincidencia in PATRON_TERMINOS_CLINICOS.findall(texto)
        }
        return encontrados - PALABRAS_VACIAS
