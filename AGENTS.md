# Instrucciones permanentes de Proyecto Derivaciones

## 1. Estilo de código y documentación

- Todos los nombres creados para archivos, carpetas, módulos, clases, esquemas, modelos y routers deben escribirse en español, con dos excepciones:
  - **Nombres reservados por herramientas o por la convencion interoperable del framework** (no configurables dentro de la plantilla): `AGENTS.md`, `CLAUDE.md`, `PROJECT_STATE.md`, `.agents/skills`, `.agents/rules`, `.claude/skills`, `SKILL.md` y los demas enumerados en `.agents/rules/excepciones_nominales.md`.
  - **Terminos tecnicos universales** reconocidos por la comunidad (ej: `endpoint`, `middleware`, `system_prompt`, `callback`): se conservan en ingles porque traducirlos dificulta busqueda y comunicacion. La lista completa y el criterio de inclusion estan en `.agents/rules/excepciones_nominales.md`.
- Se permite composicion mixta: termino universal + palabra en español (ej: `middleware_autenticacion`, `handler_pedidos`).
- Si una herramienta impone otro nombre tecnico no configurable, se debe documentar la excepcion antes de crearlo.
- Todo código Python debe usar type hints explícitos.
- Todo código TypeScript y Dart debe usar tipos explícitos; no se debe usar `any` o equivalentes sin una justificación documentada.
- Todos los comentarios y docstrings deben escribirse en español y siempre en tercera persona del singular.

## 2. Memoria y continuidad

- Se debe leer `PROJECT_STATE.md` antes de sugerir o modificar código.
- Después de terminar un módulo o recibir aprobación del usuario, se debe actualizar `PROJECT_STATE.md` con lo implementado, las tecnologías y versiones utilizadas, la ubicación, la forma de verificarlo y el siguiente paso lógico.
- Se debe agregar una entrada cronológica en `documentacion/REGISTRO_CAMBIOS.md` sin borrar entradas anteriores.
- Se debe actualizar el estado real de las tareas en `documentacion/PLAN_DESARROLLO.md`.
- Se debe mantener `documentacion/DOCUMENTACION_TECNICA.md` sincronizado con la implementación comprobada.
- Antes de cerrar un cambio material, se debe revisar `documentacion/GUIA_OPERACION.md` y actualizarla si aplica; si no aplica, el cierre debe indicarlo explícitamente.

## 3. Arquitectura y seguridad

- Priorizar simplicidad, modularidad, separacion de responsabilidades, seguridad, mantenibilidad, reproducibilidad y evaluacion objetiva proporcionales a un desafio de 4 a 6 horas.
- Ejecutar ocultamiento de PII de forma obligatoria antes de cualquier clasificacion o llamada externa; prohibido filtrar datos personales en salidas o prompts.
- Mantener separados requerimientos oficiales, decisiones arquitectonicas, propuestas pendientes de evaluacion, instrucciones operativas para agentes y estado/progreso.
- Evitar sobreingenieria, documentacion redundante e incorporacion automatica de skills o dependencias innecesarias.
- Conservar el entregable desacoplado y ejecutable sin depender de agent-framework.

Toda capacidad de cuenta, operador, tienda, correo, pago o datos privados registra sus amenazas, invariantes y pruebas en documentacion/MATRIZ_RIESGOS.md antes de implementarse. Cada lectura y mutación privada comprueba actor y propiedad en el servidor, incluidas Server Actions invocadas por POST directo. Los secretos, tokens y datos de tarjeta no aparecen en logs, respuestas o variables públicas. La selección de una Skill no acredita sus controles.

## 4. Prioridad del MVP

### Obligatorio para declarar el MVP

- Ocultar telefonos, correos, RUT y nombres inventados antes de procesar o enviar a un modelo externo, con cero fugas en salidas o prompts (R4, CA2).
- Emitir por cada derivacion especialidad (Cardiologia, Traumatologia, Dermatologia, Gastroenterologia, Salud mental u Otra), urgencia (Urgente, Preferente, Regular o Revision humana), explicacion de hasta 30 palabras citando al menos un dato del texto y marca de confianza (R1, R2, CA3).
- Garantizar cero derivaciones Urgentes clasificadas como Regular; los casos dudosos o con senales de alarma pasan a Revision humana (R3, CA1).
- Implementar una regla simple de palabras clave como linea base comparativa y respaldo automatico marcado cuando falle el servicio de IA (R5, R6, CA4).
- Ejecutar evaluacion reproducible sobre las 40 derivaciones etiquetadas, generar salida.csv conforme a formato_salida.md, justificar metrica vs. regla simple y explicar 3 errores (R5, CA5).
- Entregar codigo reproducible y README (decisiones, resultados, limites, resguardos de privacidad y costo estimado por derivacion) ejecutables independientemente de agent-framework.

### Importante si el plazo lo permite

- Procesar las 80 derivaciones sin etiqueta como prueba adicional de robustez y validacion de formato.
- Incorporar pruebas automatizadas especificas para sintomas negados y urgentes sin palabras clave tipicas.

### Fuera del MVP inmediato

- Uso clinico real o toma de decisiones automatizada sin intervencion humana (datos 100 % ficticios; el componente solo propone, R7).
- Sobreingenieria: APIs web, frontend, bases de datos, RAG, fine-tuning, sistemas multiagente o dependencias no justificadas para un desafio de 4 a 6 horas.
- Comenzar la implementacion del componente de clasificacion antes de revisar los archivos oficiales (y el documento de contexto previo) y acordar estructura, tecnologias, arquitectura y plan de trabajo.

## 5. Definición de terminado

Toda implementación sigue TDD paso a paso (escribir primero una prueba que falle, implementar el código mínimo para aprobarla y refactorizar), explicando al usuario qué verifica cada prueba, qué criterio protege y cómo ejecutarla.

Un módulo solo se considera terminado cuando el código está implementado, todas las verificaciones obligatorias pasan y existe una forma reproducible de ejecutarlo. Primero se debe ejecutar `scripts/validar_cierre_tarea.py . --solo-verificaciones`; solo un código cero habilita actualizar documentación de cierre. Después se ejecuta la puerta completa con los archivos y documentos reales. Un código distinto de cero, `FALLIDO`, `NO_EJECUTADO` o `NO_DISPONIBLE` bloqueante significa que el trabajo permanece incompleto y no puede reinterpretarse mediante una afirmación textual.

En Next.js, lint, build, tipos y pruebas son mínimos aunque se retiren sus scripts o se omitan del contrato. El contrato v2 agrega capacidades y ámbito; cuenta, operador, tienda, pagos y datos persistentes requieren sus controles de integración, seguridad, E2E y esquema/migraciones. Un ejecutor sin casos o evidencia no aprueba. Se declara un solo gestor y lockfile. La CI estática no sustituye las pruebas ejecutables. Local, integracion-controlada, sandbox-real y publicacion conservan evidencia separada; publicación requiere su puerta externa y una instalación congelada.

## 6. Skills del proyecto

- Se deben consultar las Skills locales en `.agents/skills` cuando la tarea coincida con su descripción o el usuario las invoque explícitamente.
- Se debe leer completamente el `SKILL.md` seleccionado antes de actuar.
- Se deben resolver scripts y referencias desde el directorio de la Skill correspondiente.
- Se debe usar `$cerrar-modulo` después de completar y verificar un módulo.
- Se debe usar `$lecciones-aprendidas` antes de repetir una depuración difícil ya registrada.
- Se debe considerar `$optimizar-contexto` solo ante auditoría solicitada, exploración repetida, más de diez rutas relevantes, dos ciclos fallidos o presión observable de contexto. No se activa por defecto en una implementación acotada, aunque cruce frontend y backend. El índice local se usa solo cuando la exploración ya es necesaria; si es fresco, reemplaza el listado inicial y se actualiza solo ante ausencia, contradicción o cambio externo.
- Se debe usar `$probar-e2e` cuando corresponda comprobar un flujo completo entre componentes.
- Se debe considerar `$diagnosticar-tarea` antes de invocar al agente en tareas con pruebas fallidas o errores reproducibles. Ejecutar `python scripts/diagnosticar_tarea.py <raiz>` y respetar su codigo de salida. El diagnostico distingue cobertura declarada o inferida y nunca convierte ausencia de pruebas en aprobacion.
- Solo se pueden invocar Skills cuyo `SKILL.md` exista en esta instancia. Las recomendaciones de otras Skills requieren confirmación antes de incorporarlas desde el framework fuente.

## 7. Operación con diferentes agentes

### Con Antigravity

- Se deben usar `.agents/rules/` y `.agents/skills/` como mecanismos nativos del proyecto.
- La regla `00-contexto-framework.md` exige leer `AGENTS.md` y `PROJECT_STATE.md`.
- Solo se deben invocar Skills instaladas en la instancia.

### Con Claude

- Se deben comprobar las herramientas y permisos de la sesion antes de asumir acceso a archivos o terminal.
- `CLAUDE.md` importa `AGENTS.md`, `PROJECT_STATE.md` y las reglas especificas.
- `.claude/skills/` contiene adaptadores generados que remiten a la unica copia canonica en `.agents/skills/`.
- Se debe usar `documentacion/prompts/SYSTEM_PROMPT_BASE.md` junto con el delta correspondiente cuando la configuracion lo requiera.
- Se debe consultar `.agents/rules/claude.md` para reglas especificas.

### Con Cursor

- Se deben usar `AGENTS.md` y `.agents/skills/` mediante su descubrimiento nativo.
- Se debe leer `PROJECT_STATE.md` antes de modificar codigo.
- Se deben comprobar las Skills visibles y los permisos de la sesion antes de actuar.

### Con Codex

- Se deben comprobar el sandbox, las rutas autorizadas, la red y las herramientas disponibles.
- Se deben aplicar todas las reglas de `AGENTS.md` y consultar la documentacion pertinente.
- Se deben usar solamente las Skills instaladas y expuestas en la sesion.

### Nota de compatibilidad

Estas reglas son agnosticas del agente. Si una capacidad declarada por la plataforma contradice este documento, prevalece la capacidad observable y se actualiza la documentacion del proyecto.
