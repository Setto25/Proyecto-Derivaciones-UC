"""Capa determinista de seguridad clínica para prevenir subtriaje y baja confianza."""

from __future__ import annotations

from derivaciones.modelos import (
    ConfiguracionEspecialidades,
    ConfiguracionUrgencias,
    PropuestaClasificacion,
)
from derivaciones.validador_respuesta import ResultadoValidacionRespuesta


class CapaSeguridad:
    """Aplica invariantes clínicas y umbrales de confianza definidos en urgencias.yaml."""

    def __init__(
        self,
        especialidades: ConfiguracionEspecialidades,
        urgencias: ConfiguracionUrgencias,
    ) -> None:
        """Prepara catálogos, marcadores de negación y señales críticas desde YAML."""
        self._especialidades = especialidades
        self._urgencias = urgencias

    def detectar_senales_criticas_no_negadas(self, texto_anonimizado: str) -> tuple[str, ...]:
        """Busca combinaciones de riesgo crítico que no estén explícitamente negadas."""
        texto_normalizado = " ".join(texto_anonimizado.lower().split())
        activadas: list[str] = []

        # Evalúa cada regla compuesta exigiendo coincidencia positiva en todos sus grupos.
        for senal in self._urgencias.senales_seguridad_critica:
            cumple_todos = all(
                any(
                    self._aparece_sin_negacion(texto_normalizado, termino)
                    for termino in grupo
                )
                for grupo in senal.requiere_todos
            )
            if cumple_todos:
                activadas.append(senal.descripcion)

        return tuple(activadas)

    def aplicar(
        self,
        propuesta: PropuestaClasificacion,
        texto_anonimizado: str,
        validacion: ResultadoValidacionRespuesta,
    ) -> PropuestaClasificacion:
        """Promueve a Revisión humana si falla la validación, hay señal crítica o baja confianza."""
        especialidad_segura = (
            propuesta.especialidad
            if propuesta.especialidad in self._especialidades.nombres_validos
            else self._especialidades.especialidad_por_defecto
        )
        urgencia_revision = self._urgencias.urgencia_revision_humana
        urgencia_regular = self._urgencias.urgencia_por_defecto

        # Primer bloqueo: respuesta con errores de catálogo, longitud o falta de cita textual.
        if not validacion.es_valida:
            motivo = "; ".join(validacion.motivos_error)
            return self._construir_revision(
                propuesta=propuesta,
                especialidad=especialidad_segura,
                urgencia_revision=urgencia_revision,
                texto_anonimizado=texto_anonimizado,
                motivo=f"Validación de respuesta fallida: {motivo}",
            )

        # Segundo bloqueo: impide clasificar como Regular un caso con señales críticas activas.
        if (
            self._urgencias.prohibir_urgente_como_regular
            and propuesta.urgencia == urgencia_regular
        ):
            senales = self.detectar_senales_criticas_no_negadas(texto_anonimizado)
            if senales:
                return self._construir_revision(
                    propuesta=propuesta,
                    especialidad=especialidad_segura,
                    urgencia_revision=urgencia_revision,
                    texto_anonimizado=texto_anonimizado,
                    motivo=f"Señal crítica detectada sin negación: {', '.join(senales)}",
                )

        # Tercer bloqueo: deriva a revisión si la confianza no alcanza el umbral configurado.
        if (
            propuesta.confianza < self._urgencias.umbral_confianza_revision
            and propuesta.urgencia != urgencia_revision
        ):
            motivo_base = (
                f"Confianza insuficiente ({propuesta.confianza:.2f} < "
                f"{self._urgencias.umbral_confianza_revision:.2f})"
            )
            motivo_detallado = (
                f"{motivo_base}: {propuesta.detalle_confianza}"
                if propuesta.detalle_confianza
                else motivo_base
            )
            return self._construir_revision(
                propuesta=propuesta,
                especialidad=especialidad_segura,
                urgencia_revision=urgencia_revision,
                texto_anonimizado=texto_anonimizado,
                motivo=motivo_detallado,
            )

        return propuesta

    def _aparece_sin_negacion(self, texto_normalizado: str, termino: str) -> bool:
        """Verifica si alguna ocurrencia del término aparece sin negación dentro de su cláusula."""
        objetivo = termino.lower()
        indice = texto_normalizado.find(objetivo)
        while indice != -1:
            if not self._clausula_negada_antes(texto_normalizado, indice):
                return True
            indice = texto_normalizado.find(objetivo, indice + len(objetivo))
        return False

    def _clausula_negada_antes(self, texto_normalizado: str, posicion: int) -> bool:
        """Comprueba si existe un marcador de negación desde el último delimitador de cláusula."""
        limites = [texto_normalizado.rfind(sep, 0, posicion) for sep in (".", ";", ",")]
        inicio_clausula = max(limites) + 1
        segmento_previo = texto_normalizado[inicio_clausula:posicion]
        return any(
            marcador.lower() in segmento_previo
            for marcador in self._urgencias.marcadores_negacion
        )

    def _construir_revision(
        self,
        propuesta: PropuestaClasificacion,
        especialidad: str,
        urgencia_revision: str,
        texto_anonimizado: str,
        motivo: str,
    ) -> PropuestaClasificacion:
        """Genera una propuesta segura en Revisión humana conservando marca de respaldo."""
        extracto = " ".join(texto_anonimizado.split()[:10])
        cuerpo = f"Derivada a revisión humana por seguridad clínica; refiere: {extracto}."
        prefijo = self._urgencias.prefijo_respaldo
        explicacion_cruda = f"{prefijo} {cuerpo}" if propuesta.es_respaldo else cuerpo
        palabras = explicacion_cruda.split()[: self._urgencias.max_palabras_explicacion]

        return PropuestaClasificacion(
            derivacion_id=propuesta.derivacion_id,
            especialidad=especialidad,
            urgencia=urgencia_revision,
            explicacion=" ".join(palabras),
            confianza=propuesta.confianza,
            origen="capa_seguridad",
            es_respaldo=propuesta.es_respaldo,
            motivo_revision=motivo,
            detalle_confianza=propuesta.detalle_confianza,
            tokens_entrada=propuesta.tokens_entrada,
            tokens_salida=propuesta.tokens_salida,
        )
