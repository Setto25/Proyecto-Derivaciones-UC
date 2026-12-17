# Matriz de riesgos — Proyecto Derivaciones

**Última actualización:** 2026-12-16

Cada capacidad sensible y cada riesgo clínico-operativo del sistema registra sus amenazas, invariantes, controles y pruebas reproducibles antes de implementarse. Una capacidad sin controles y pruebas reproducibles queda pendiente; la matriz no acredita una certificación clínica ni de producción.

## Riesgos vigentes de Proyecto Derivaciones

| ID | Activo y actor | Amenaza y límite de confianza | Invariante y control | Prueba y puerta | Ámbito y estado |
|---|---|---|---|---|---|
| PD-01 | Datos de derivación y salidas (`documentos UC/derivaciones.csv`, `salidas/salida.csv`) | Fuga de correo, teléfono, RUT (con dígito verificador inválido) o nombre hacia el LLM externo o hacia el CSV final | `src/derivaciones/anonimizador.py` + `configuracion/privacidad.yaml`: reemplazo previo, compuerta por longitud mínima/identificador residual antes del LLM y `verificar_fila_salida` antes de exportar | `uv run pytest pruebas/test_anonimizador.py -v` (`9 passed` sobre las 120 filas reales) + inspección visual en terminal | Local — Aprobado (2026-12-16) |
| PD-02 | Credenciales y configuración (`configuracion/llm.yaml`, `.env`) | Secreto literal guardado en YAML o expresión regular/catálogo malformado al iniciar | `src/derivaciones/modelos.py` (`PATRON_VARIABLE_ENTORNO`) + `src/derivaciones/validador_configuracion.py`: carga *fail-fast* y bloqueo de claves literales en `variable_api_key` | `uv run pytest pruebas/test_validador_configuracion.py -v` (`9 passed`) | Local — Aprobado (2026-12-16) |
| PD-03 | Priorización clínica y paciente ficticio | Clasificar una derivación `Urgente` como `Regular` o aceptar salidas malformadas del LLM sin evidencia ni límite de 30 palabras | Capa de seguridad determinista + validación de formato, categorías vigentes y cita textual (`configuracion/urgencias.yaml`) | Pruebas TDD de Pasos 5 y 6 | Local — Pendiente |
| PD-04 | Disponibilidad del proveedor de IA (`gemini`, `openai`, `deepseek`, `ollama`) | Fallo HTTP, timeout, cuota agotada o ausencia de API key | Conmutación automática al clasificador baseline por reglas marcado explícitamente con `[Respaldo]` | Pruebas TDD de Pasos 4 y 6 | Local — Pendiente |

## Capacidades descartadas de la plantilla

Las filas genéricas del entorno comercial distribuidas originalmente por la plantilla (`R01` cuenta del comprador, `R02` panel del operador, `R03` inventario y pedidos, `R04` pagos, `R05` enlaces/sesiones comerciales y `R06` outbox de correo comercial) fueron retiradas por estar fuera del alcance del desafío individual UC CHRISTUS (sin cuentas, pagos, tienda ni base de datos). Si en el futuro se incorporara alguna de esas capacidades, deberá volver a registrarse su fila de riesgo antes de implementarla.

Para cada fila se registra ruta del control, comando, fecha, resultado y evidencia sin secretos, distinguiendo entre ámbito local, integración controlada, sandbox real y publicación.
