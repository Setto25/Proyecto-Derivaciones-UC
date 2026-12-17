"""Anonimizador de datos personales y compuertas de privacidad configuradas desde YAML."""

from __future__ import annotations

import re

from derivaciones.modelos import (
    ConfiguracionPrivacidad,
    PatronAuditoriaPrivacidad,
    RegistroSalidaCSV,
    ReglaPrivacidad,
    ResultadoAnonimizacion,
)

# Detecta marcadores generados por el anonimizador para descontarlos del contenido clínico útil.
PATRON_MARCADOR_REEMPLAZO = re.compile(r"\[[A-Z0-9_]+\]")
PATRON_CARACTERES_NO_CLINICOS = re.compile(r"[\W_]+", re.UNICODE)


class AnonimizadorPrivacidad:
    """Aplica ocultamiento PII y auditorías de entrada y salida según privacidad.yaml."""

    def __init__(self, configuracion: ConfiguracionPrivacidad) -> None:
        """Precompila reglas de reemplazo y patrones de auditoría residual desde YAML."""
        self._configuracion = configuracion
        # Compila cada regla una sola vez al iniciar para optimizar el procesamiento por lotes.
        self._reglas_compiladas: tuple[tuple[ReglaPrivacidad, re.Pattern[str]], ...] = tuple(
            (regla, regla.compilar()) for regla in configuracion.reglas
        )
        # Compila patrones independientes de segunda comprobación para detectar fugas residuales.
        self._patrones_auditoria: tuple[
            tuple[PatronAuditoriaPrivacidad, re.Pattern[str]], ...
        ] = tuple(
            (patron, patron.compilar())
            for patron in configuracion.patrones_auditoria_residual
        )
        # Conserva los textos de reemplazo para excluirlos al medir la longitud clínica útil.
        self._marcadores_reemplazo: tuple[str, ...] = tuple(
            dict.fromkeys(regla.reemplazo for regla in configuracion.reglas)
        )

    def anonimizar(self, texto: str) -> ResultadoAnonimizacion:
        """Oculta PII en el texto y evalúa si es apto para avanzar al clasificador."""
        texto_actual = texto
        conteo_reemplazos: dict[str, int] = {}
        tipos_detectados: list[str] = []

        # Ejecuta las reglas en el orden declarado en YAML para evitar colisiones entre patrones.
        for regla, patron in self._reglas_compiladas:
            texto_actual, cantidad = patron.subn(regla.reemplazo, texto_actual)
            if cantidad > 0:
                conteo_reemplazos[regla.tipo] = conteo_reemplazos.get(regla.tipo, 0) + cantidad
                if regla.tipo not in tipos_detectados:
                    tipos_detectados.append(regla.tipo)

        identificadores_residuales = self.detectar_identificadores_residuales(texto_actual)
        longitud_util = self._calcular_longitud_util(texto_actual)
        politica = self._configuracion.politica_entrada

        # Bloquea el flujo antes de llamar a un modelo externo si persiste PII residual.
        if identificadores_residuales and politica.bloquear_si_identificador_residual:
            tipos_texto = ", ".join(identificadores_residuales)
            return ResultadoAnonimizacion(
                texto_anonimizado=texto_actual,
                tipos_detectados=tuple(tipos_detectados),
                conteo_reemplazos=conteo_reemplazos,
                es_utilizable=False,
                identificadores_residuales=identificadores_residuales,
                motivo_bloqueo=f"Persiste identificador residual tras anonimizar: {tipos_texto}",
            )

        # Bloquea textos que quedan casi vacíos al retirar datos personales.
        if longitud_util < politica.longitud_minima_util:
            return ResultadoAnonimizacion(
                texto_anonimizado=texto_actual,
                tipos_detectados=tuple(tipos_detectados),
                conteo_reemplazos=conteo_reemplazos,
                es_utilizable=False,
                identificadores_residuales=identificadores_residuales,
                motivo_bloqueo=(
                    f"Longitud clínica insuficiente tras anonimizar "
                    f"({longitud_util} < {politica.longitud_minima_util})"
                ),
            )

        return ResultadoAnonimizacion(
            texto_anonimizado=texto_actual,
            tipos_detectados=tuple(tipos_detectados),
            conteo_reemplazos=conteo_reemplazos,
            es_utilizable=True,
            identificadores_residuales=identificadores_residuales,
            motivo_bloqueo=None,
        )

    def detectar_identificadores_residuales(self, texto: str) -> tuple[str, ...]:
        """Busca rastros de identificadores personales mediante los patrones de auditoría."""
        residuales: list[str] = []
        for patron_cfg, patron in self._patrones_auditoria:
            if patron.search(texto) and patron_cfg.tipo not in residuales:
                residuales.append(patron_cfg.tipo)
        return tuple(residuales)

    def verificar_fila_salida(self, registro: RegistroSalidaCSV) -> tuple[bool, tuple[str, ...]]:
        """Comprueba que ninguna columna de la fila CSV contenga datos personales al exportar."""
        # Permite desactivar el control solo si la política de salida lo indica explícitamente.
        if not self._configuracion.politica_salida.verificar_fila_antes_exportar:
            return (True, ())

        campos_salida = (
            registro.derivacion_id,
            registro.especialidad,
            registro.urgencia,
            registro.explicacion,
        )
        detectados: list[str] = []

        # Verifica cada campo textual tanto con patrones de auditoría como con reglas activas.
        for campo in campos_salida:
            for tipo in self.detectar_identificadores_residuales(campo):
                if tipo not in detectados:
                    detectados.append(tipo)
            for regla, patron in self._reglas_compiladas:
                if patron.search(campo) and regla.tipo not in detectados:
                    detectados.append(regla.tipo)

        return (len(detectados) == 0, tuple(detectados))

    def _calcular_longitud_util(self, texto_anonimizado: str) -> int:
        """Mide los caracteres alfanuméricos restantes tras descontar marcadores de PII."""
        depurado = texto_anonimizado
        for marcador in self._marcadores_reemplazo:
            depurado = depurado.replace(marcador, " ")
        depurado = PATRON_MARCADOR_REEMPLAZO.sub(" ", depurado)
        # Conserva solo letras y dígitos para ignorar signos de puntuación o espacios sueltos.
        solo_contenido = PATRON_CARACTERES_NO_CLINICOS.sub("", depurado)
        return len(solo_contenido)
