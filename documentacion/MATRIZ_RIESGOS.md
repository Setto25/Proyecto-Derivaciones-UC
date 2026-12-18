# Matriz de riesgos — Proyecto Derivaciones

**Última actualización:** 2026-12-18

Cada capacidad sensible y cada riesgo clínico-operativo del sistema registra sus amenazas, invariantes, controles y pruebas reproducibles antes de implementarse. Una capacidad sin controles y pruebas reproducibles queda pendiente; la matriz no acredita una certificación clínica ni de producción.

## Riesgos vigentes de Proyecto Derivaciones

| ID | Activo y actor | Amenaza y límite de confianza | Invariante y control | Prueba y puerta | Ámbito y estado |
|---|---|---|---|---|---|
| PD-01 | Datos de derivación y salidas (`documentos UC/derivaciones.csv`, `salidas/salida.csv`) | Fuga de correo, teléfono, RUT (con dígito verificador inválido) o nombre hacia el LLM externo o hacia el CSV final | `src/derivaciones/anonimizador.py` + `configuracion/privacidad.yaml`: reemplazo previo, compuerta por longitud mínima/identificador residual antes del LLM y `verificar_fila_salida` antes de exportar | `uv run pytest pruebas/test_anonimizador.py -v` (`9 passed` sobre las 120 filas reales) + `test_clasificador_ia.py` + inspección visual | Local — Aprobado (2026-12-18) |
| PD-02 | Credenciales y configuración (`configuracion/llm.yaml`, `.env`) | Secreto literal guardado en YAML o expresión regular/catálogo malformado al iniciar | `src/derivaciones/modelos.py` (`PATRON_VARIABLE_ENTORNO`) + `src/derivaciones/validador_configuracion.py`: carga *fail-fast* y bloqueo de claves literales en `variable_api_key` | `uv run pytest pruebas/test_validador_configuracion.py -v` (`10 passed`) | Local — Aprobado (2026-12-18) |
| PD-03 | Priorización clínica y paciente ficticio | Clasificar una derivación `Urgente` como `Regular` o aceptar salidas malformadas del LLM sin evidencia ni límite de 30 palabras | `src/derivaciones/validador_respuesta.py` + `src/derivaciones/capa_seguridad.py` + `configuracion/urgencias.yaml`: validación de categorías, cita textual, límite de palabras, señales críticas no negadas y umbral `0.70` hacia `Revisión humana` | `uv run pytest pruebas/test_validador_respuesta.py pruebas/test_capa_seguridad.py pruebas/test_orquestador.py -v` (`17 passed`) + `0 Urg->Reg` en corridas reales con Gemini | Local y externo controlado — Aprobado (2026-12-18) |
| PD-04 | Disponibilidad del proveedor de IA (`gemini`, `openai`, `deepseek`, `ollama`) | Fallo HTTP, timeout, cuota agotada o ausencia de API key | `src/derivaciones/adaptador_llm.py` + `src/derivaciones/orquestador.py` + `src/derivaciones/clasificador_reglas.py`: reintento transitorio configurable y conmutación automática al baseline marcado con `[Respaldo]` | `uv run pytest pruebas/test_adaptador_llm.py pruebas/test_orquestador.py -v` + corrida real de estrés con `93/120` fallbacks (`0 Urg->Reg`, `0` fugas PII) | Local y externo controlado — Aprobado (2026-12-18) |
| PD-05 | Prompt enviado al LLM (`TEXTO_DERIVACION` en `src/derivaciones/clasificador_ia.py`) | Inyección de instrucciones maliciosas (*prompt injection*) dentro del texto libre de una derivación | `SYSTEM_PROMPT_GENERICO` delimita `TEXTO_DERIVACION` exclusivamente como datos e ignora instrucciones embebidas; `ValidadorRespuesta` + `CapaSeguridad` + `verificar_fila_salida` bloquean salidas fuera de catálogo o con PII | `uv run pytest pruebas/test_clasificador_ia.py pruebas/test_validador_respuesta.py -v` (`13 passed`) | Local — Aprobado (2026-12-18) |

## Capacidades descartadas de la plantilla

Las filas genéricas del entorno comercial distribuidas originalmente por la plantilla (`R01` cuenta del comprador, `R02` panel del operador, `R03` inventario y pedidos, `R04` pagos, `R05` enlaces/sesiones comerciales y `R06` outbox de correo comercial) fueron retiradas por estar fuera del alcance del desafío individual UC CHRISTUS (sin cuentas, pagos, tienda ni base de datos). Si en el futuro se incorporara alguna de esas capacidades, deberá volver a registrarse su fila de riesgo antes de implementarla.

Para cada fila se registra ruta del control, comando, fecha, resultado y evidencia sin secretos, distinguiendo entre ámbito local, integración controlada, sandbox real y publicación.
