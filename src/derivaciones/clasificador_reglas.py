"""Clasificador baseline por reglas de palabras clave y respaldo automático desde YAML."""

from __future__ import annotations

from derivaciones.modelos import (
    ConfiguracionEspecialidades,
    ConfiguracionUrgencias,
    DefinicionEspecialidad,
    OrigenPropuesta,
    PropuestaClasificacion,
)


class ClasificadorReglas:
    """Clasifica derivaciones usando únicamente reglas declaradas en especialidades y urgencias."""

    def __init__(
        self,
        especialidades: ConfiguracionEspecialidades,
        urgencias: ConfiguracionUrgencias,
    ) -> None:
        """Prepara el catálogo ordenado y resuelve niveles prioritarios desde YAML."""
        self._especialidades = especialidades
        self._urgencias = urgencias
        # Ordena las especialidades una sola vez para resolver desempates de forma determinista.
        self._especialidades_ordenadas: tuple[DefinicionEspecialidad, ...] = tuple(
            sorted(especialidades.especialidades, key=lambda item: item.prioridad_baseline)
        )
        # Resuelve los niveles de urgencia desde YAML sin fijar literales en el código.
        niveles_ordenados = sorted(urgencias.niveles, key=lambda nivel: nivel.prioridad)
        self._nombre_urgente: str = (
            niveles_ordenados[0].nombre if niveles_ordenados else urgencias.urgencia_por_defecto
        )
        self._nombre_preferente: str = (
            niveles_ordenados[1].nombre
            if len(niveles_ordenados) > 1
            else urgencias.urgencia_por_defecto
        )

    def clasificar(
        self,
        derivacion_id: str,
        texto_anonimizado: str,
        *,
        es_respaldo: bool = False,
    ) -> PropuestaClasificacion:
        """Asigna especialidad y urgencia por coincidencia literal de palabras clave."""
        texto_normalizado = " ".join(texto_anonimizado.lower().split())

        especialidad, pistas_esp = self._detectar_especialidad(texto_normalizado)
        urgencia, pistas_urg = self._detectar_urgencia(texto_normalizado)

        # Calcula confianza según si hubo evidencia en ambos ejes, en uno solo o en ninguno.
        if pistas_esp and pistas_urg:
            confianza = 0.78
        elif pistas_esp or pistas_urg:
            confianza = 0.65
        else:
            confianza = 0.45

        explicacion = self._construir_explicacion(
            texto_anonimizado=texto_anonimizado,
            pistas=[*pistas_urg, *pistas_esp],
            es_respaldo=es_respaldo,
        )
        origen: OrigenPropuesta = "respaldo" if es_respaldo else "baseline"

        return PropuestaClasificacion(
            derivacion_id=derivacion_id,
            especialidad=especialidad,
            urgencia=urgencia,
            explicacion=explicacion,
            confianza=confianza,
            origen=origen,
            es_respaldo=es_respaldo,
        )

    def _detectar_especialidad(self, texto_normalizado: str) -> tuple[str, list[str]]:
        """Evalúa primero señales explícitas y luego conteo de palabras clave configuradas."""
        # Prioriza derivaciones explícitas (ej. 'derivar a endocrinología') antes que síntomas.
        for definicion in self._especialidades_ordenadas:
            for senal in definicion.senales_explicitas_baseline:
                if senal.lower() in texto_normalizado:
                    return definicion.nombre, [senal]

        mejor_nombre = self._especialidades.especialidad_por_defecto
        mejores_pistas: list[str] = []
        mejor_conteo = 0

        # Selecciona la especialidad con mayor cantidad de términos coincidentes.
        for definicion in self._especialidades_ordenadas:
            coincidencias = [
                termino
                for termino in definicion.palabras_clave_baseline
                if termino.lower() in texto_normalizado
            ]
            if len(coincidencias) > mejor_conteo:
                mejor_conteo = len(coincidencias)
                mejor_nombre = definicion.nombre
                mejores_pistas = coincidencias

        return mejor_nombre, mejores_pistas

    def _detectar_urgencia(self, texto_normalizado: str) -> tuple[str, list[str]]:
        """Evalúa palabras clave simples de urgencia y preferencia sin analizar negaciones."""
        # Revisa primero términos urgentes para mantener comportamiento simple y comparable.
        pistas_urgentes = [
            termino
            for termino in self._urgencias.reglas_baseline.urgente_palabras_clave
            if termino.lower() in texto_normalizado
        ]
        if pistas_urgentes:
            return self._nombre_urgente, pistas_urgentes

        pistas_preferentes = [
            termino
            for termino in self._urgencias.reglas_baseline.preferente_palabras_clave
            if termino.lower() in texto_normalizado
        ]
        if pistas_preferentes:
            return self._nombre_preferente, pistas_preferentes

        return self._urgencias.urgencia_por_defecto, []

    def _construir_explicacion(
        self,
        texto_anonimizado: str,
        pistas: list[str],
        es_respaldo: bool,
    ) -> str:
        """Construye una explicación acotada citando términos del texto y marca de respaldo."""
        pistas_unicas = list(dict.fromkeys(pistas))
        if pistas_unicas:
            cuerpo = f"Coincidencia por reglas en: {', '.join(pistas_unicas[:3])}."
        else:
            # Cita un extracto breve del texto anonimizado cuando no hubo coincidencias directas.
            extracto = " ".join(texto_anonimizado.split()[:8])
            cuerpo = f"Sin palabras clave directas; texto refiere: {extracto}."

        texto_final = f"{self._urgencias.prefijo_respaldo} {cuerpo}" if es_respaldo else cuerpo
        palabras = texto_final.split()
        limite = self._urgencias.max_palabras_explicacion
        if len(palabras) > limite:
            return " ".join(palabras[:limite])
        return texto_final
