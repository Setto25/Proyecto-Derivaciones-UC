# Matriz de riesgos por capacidad

## Contrato del entorno comercial — controles previstos, 2026-10-14

El estándar distribuye función, clasificación, valores admitidos y perfiles de las variables. El validador informa nombres y motivos, sin valores, conexiones o escrituras del archivo privado. La generación produce ejemplos desde el contrato, nunca desde secretos existentes. Comprueba cuatro perfiles, correo, migraciones y cobertura del consumidor; las CLI conservan .env y rechazan conflictos de archivos gestionados sin cambios parciales. Validar formato no acredita credenciales, DNS, entrega de correo ni cobros reales.

Registra el riesgo antes de implementar cuentas, operadores, tienda, correo, pagos o datos persistentes. Una capacidad sin controles y pruebas reproducibles queda pendiente. La matriz no acredita una certificación.

| ID | Activo y actor | Amenaza y límite de confianza | Invariante y control | Prueba y puerta | Ámbito y estado |
|---|---|---|---|---|---|
| R01 | Cuenta del comprador | Enlace reenviado, consumo por escáner, sesión fijada | Token aleatorio almacenado como hash, vencimiento, consumo único por POST e intención ligada al navegador y correo | Uso ajeno/repetido/caducado y revocación; seguridad/e2e | Sin ejecutar |
| R02 | Panel del operador | POST directo o escalada desde comprador | Sesión revocable, política de rol en cada lectura y mutación | Acción HTTP sin sesión y rol ajeno; seguridad/e2e | Sin ejecutar |
| R03 | Inventario y pedido | Carreras, repetición, reserva abusiva | Transacción, stock no negativo, cuotas persistentes, idempotencia por propietario y contenido | Última unidad simultánea, clave robada y vencimiento repetido; integración | Sin ejecutar |
| R04 | Pago | Retorno falso, firma falsa, cuenta/importe alterado | Firma y API autoritativa, transición válida, conciliación | Casos negativos controlados; sandbox real separado | Sin ejecutar |
| R05 | Privacidad | Correo o token en log, URL, caché o Referer | Minimización, redacción, no-store, no-referrer, enlace privado con caducidad/rotación | Lectura ajena, headers y limpieza; seguridad | Sin ejecutar |
| R06 | Correo y operación | Caída, doble envío, cambio obsoleto | Outbox durable con lease y clave estable, versión del catálogo, auditoría y restauración | Fallo/reinicio, workers concurrentes, respaldo restaurado | Sin ejecutar |

Para cada fila registra ruta del control, comando, fecha, resultado y evidencia sin secretos. Distingue local, integracion-controlada, sandbox-real y publicacion. Ajusta amenazas al producto; conserva decisiones descartadas y su motivo. La selección de una Skill no reemplaza la implementación ni sus pruebas.
