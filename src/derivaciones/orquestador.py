"""Orquestador de extremo a extremo que coordina privacidad, IA, respaldo y seguridad."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from derivaciones.adaptador_llm import AdaptadorLLM, ErrorAdaptadorLLM, crear_adaptador_llm
from derivaciones.anonimizador import AnonimizadorPrivacidad
from derivaciones.capa_seguridad import CapaSeguridad
from derivaciones.clasificador_ia import (
    ClasificadorIA,
    ErrorPrivacidadSaliente,
    ErrorRespuestaIA,
)
from derivaciones.clasificador_reglas import ClasificadorReglas
from derivaciones.modelos import (
    ConfiguracionSistema,
    DerivacionEntrada,
    ModeloEstricto,
    PropuestaClasificacion,
    RegistroSalidaCSV,
)
from derivaciones.validador_respuesta import ValidadorRespuesta


class ResultadoDerivacion(ModeloEstricto):
    """Agrupa la fila CSV final, la propuesta trazable y el estado de privacidad/respaldo."""

    registro_csv: RegistroSalidaCSV
    propuesta_final: PropuestaClasificacion
    tipos_pii_ocultados: tuple[str, ...] = ()
    hubo_fallback: bool = False
    motivo_fallback: str | None = None


class OrquestadorClasificacion:
    """Coordina todas las compuertas y clasificadores definidos en la arquitectura."""

    def __init__(
        self,
        configuracion: ConfiguracionSistema,
        *,
        adaptador_llm: AdaptadorLLM | None = None,
    ) -> None:
        """Instancia los componentes del pipeline a partir de la configuración YAML."""
        self._config = configuracion
        self._anonimizador = AnonimizadorPrivacidad(configuracion.privacidad)
        self._clasificador_reglas = ClasificadorReglas(
            configuracion.especialidades,
            configuracion.urgencias,
        )
        adaptador = adaptador_llm or crear_adaptador_llm(
            configuracion.llm,
            especialidades=configuracion.especialidades,
            urgencias=configuracion.urgencias,
        )
        self._clasificador_ia = ClasificadorIA(
            especialidades=configuracion.especialidades,
            urgencias=configuracion.urgencias,
            anonimizador=self._anonimizador,
            adaptador=adaptador,
        )
        self._validador_respuesta = ValidadorRespuesta(
            configuracion.especialidades,
            configuracion.urgencias,
        )
        self._capa_seguridad = CapaSeguridad(
            configuracion.especialidades,
            configuracion.urgencias,
        )

    def procesar_derivacion(self, derivacion: DerivacionEntrada) -> ResultadoDerivacion:
        """Ejecuta anonimización, clasificación IA/respaldo, seguridad y control de salida."""
        resultado_anon = self._anonimizador.anonimizar(derivacion.texto)
        hubo_fallback = False
        motivo_fallback: str | None = None

        # Compuerta de entrada: si el texto no es utilizable, evita llamar a IA o reglas.
        if not resultado_anon.es_utilizable:
            propuesta_final = PropuestaClasificacion(
                derivacion_id=derivacion.derivacion_id,
                especialidad=self._config.especialidades.especialidad_por_defecto,
                urgencia=self._config.urgencias.urgencia_revision_humana,
                explicacion=(
                    "Derivada a revisión humana por compuerta de privacidad de entrada."
                ),
                confianza=0.0,
                origen="compuerta_privacidad",
                es_respaldo=False,
                motivo_revision=resultado_anon.motivo_bloqueo,
                detalle_confianza=(
                    resultado_anon.motivo_bloqueo
                    or "Bloqueada por compuerta de privacidad de entrada (0.00)."
                ),
            )
        else:
            # Intenta clasificar con IA; ante cualquier fallo conmuta al baseline marcado.
            try:
                propuesta_cruda = self._clasificador_ia.clasificar(
                    derivacion.derivacion_id,
                    resultado_anon.texto_anonimizado,
                )
            except (ErrorAdaptadorLLM, ErrorRespuestaIA, ErrorPrivacidadSaliente) as error:
                hubo_fallback = True
                motivo_fallback = str(error)
                propuesta_cruda = self._clasificador_reglas.clasificar(
                    derivacion.derivacion_id,
                    resultado_anon.texto_anonimizado,
                    es_respaldo=True,
                )

            validacion = self._validador_respuesta.validar(
                propuesta_cruda,
                resultado_anon.texto_anonimizado,
            )
            # Aplica la misma escala objetiva de pertinencia clínica a LLM y respaldo.
            senales_criticas = self._capa_seguridad.detectar_senales_criticas_no_negadas(
                resultado_anon.texto_anonimizado
            )
            confianza_objetiva = self._validador_respuesta.calcular_confianza_objetiva(
                propuesta_cruda,
                resultado_anon.texto_anonimizado,
                hay_senal_critica_no_negada=bool(senales_criticas),
            )
            propuesta_calificada = propuesta_cruda.model_copy(
                update={
                    "confianza": confianza_objetiva.puntaje,
                    "detalle_confianza": confianza_objetiva.razon,
                }
            )
            propuesta_final = self._capa_seguridad.aplicar(
                propuesta_calificada,
                resultado_anon.texto_anonimizado,
                validacion,
            )

        registro = RegistroSalidaCSV(
            derivacion_id=propuesta_final.derivacion_id,
            especialidad=propuesta_final.especialidad,
            urgencia=propuesta_final.urgencia,
            explicacion=propuesta_final.explicacion,
            confianza=propuesta_final.confianza,
        )

        # Control de privacidad de salida: impide exportar cualquier fila con PII residual.
        es_seguro, tipos_fuga = self._anonimizador.verificar_fila_salida(registro)
        if not es_seguro:
            propuesta_final = PropuestaClasificacion(
                derivacion_id=derivacion.derivacion_id,
                especialidad=self._config.especialidades.especialidad_por_defecto,
                urgencia=self._config.urgencias.urgencia_revision_humana,
                explicacion=(
                    "Fila derivada a revisión humana por control de privacidad de salida."
                ),
                confianza=0.0,
                origen="compuerta_privacidad",
                es_respaldo=propuesta_final.es_respaldo,
                motivo_revision=(
                    f"Bloqueada fuga en salida ({', '.join(tipos_fuga)}) antes de exportar."
                ),
                detalle_confianza="Bloqueada por control de privacidad de salida (0.00).",
                tokens_entrada=propuesta_final.tokens_entrada,
                tokens_salida=propuesta_final.tokens_salida,
            )
            registro = RegistroSalidaCSV(
                derivacion_id=propuesta_final.derivacion_id,
                especialidad=propuesta_final.especialidad,
                urgencia=propuesta_final.urgencia,
                explicacion=propuesta_final.explicacion,
                confianza=propuesta_final.confianza,
            )

        registro.validar_contra_configuracion(self._config)
        return ResultadoDerivacion(
            registro_csv=registro,
            propuesta_final=propuesta_final,
            tipos_pii_ocultados=resultado_anon.tipos_detectados,
            hubo_fallback=hubo_fallback,
            motivo_fallback=motivo_fallback,
        )

    def procesar_lote(
        self,
        derivaciones: Sequence[DerivacionEntrada],
        *,
        callback_progreso: Callable[[int, int, ResultadoDerivacion], None] | None = None,
    ) -> list[ResultadoDerivacion]:
        """Procesa una secuencia ordenada de derivaciones manteniendo el orden de entrada."""
        total = len(derivaciones)
        resultados: list[ResultadoDerivacion] = []
        # Notifica cada avance sin exponer textos crudos ni identificadores personales.
        for indice, derivacion in enumerate(derivaciones, start=1):
            resultado = self.procesar_derivacion(derivacion)
            resultados.append(resultado)
            if callback_progreso is not None:
                callback_progreso(indice, total, resultado)
        return resultados
