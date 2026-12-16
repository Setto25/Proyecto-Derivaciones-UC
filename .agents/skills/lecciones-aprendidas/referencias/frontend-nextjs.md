# Lecciones aprendidas — frontend-nextjs

| # | Sintoma | Causa raiz | Fecha |
|---|---|---|---|
| 1 | Falsos negativos de scroll y WebGL en headless | Renderizado por software y coordenadas de captura | 2026-09-23 |
| 2 | PostgreSQL temporal bloqueado entre suites | Reutilización de daemon con carreras de cierre | 2026-09-29 |
| 3 | createContext ausente en react-server | Contexto de enrutador fuera del runtime de Next.js | 2026-09-29 |

---

<!-- Agregar entradas debajo con el formato de SKILL.md §Formato -->

### Falsos negativos de WebGL y scroll en Chrome headless

- **Contexto**: comprueba una escena de scroll con navegador automatizado; referencia INC-006 e INC-007 de Web Scroll.
- **Error**: observa pausas, opacidad o canvas aparentemente incorrectos pese a funcionar en el navegador interactivo.
- **Causa raiz**: el renderizado por software retrasa eventos y transiciones; el recorte de captura usa coordenadas del documento para un canvas sticky.
- **Solucion**: espera un estado observable, captura el viewport con captureBeyondViewport desactivado y distingue cancelación de un evento sintético de interacción real. Conserva la prueba interactiva con GPU antes de certificar rendimiento.
- **Intentos fallidos**: acumula eventos de rueda, aumenta esperas fijas y recorta con boundingBox sin compensar el desplazamiento; ninguna técnica acredita por sí sola el estado estable.

### PostgreSQL temporal bloqueado al reutilizar un daemon

- **Contexto**: repite suites de compra e integración en Windows; referencia INC-039 e INC-040.
- **Error**: observa conexiones terminadas o ELOCKED durante stop/start del servidor persistente.
- **Causa raiz**: la reutilización conserva estado y permite carreras entre cierre y arranque; comprobar disponibilidad no prueba que el cierre anterior terminó.
- **Solucion**: crea PostgreSQL aislado por suite, aplica migraciones y seed y espera el cierre en finally. En el consumidor, startPrismaDevServer de @prisma/dev 0.25.2 usa persistenceMode stateless; el fixture del framework usa embedded-postgres. Ejecuta hijos asíncronos cuando el servicio vive en el bucle de eventos del padre.
- **Intentos fallidos**: reutiliza el daemon y alterna stop/start con esperas; mantiene degradación o bloqueo. No retira locks ajenos automáticamente.

### createContext ausente con react-server fuera de Next.js

- **Contexto**: ejecuta integración TypeScript con tsx y --conditions=react-server; referencia INC-041 e INC-042.
- **Error**: presenta createContext is not a function al importar next/navigation desde una acción.
- **Causa raiz**: react-server selecciona React sin APIs de cliente mientras el enrutador carga contexto fuera del runtime de Next.js.
- **Solucion**: comprueba reglas de negocio y PostgreSQL en integración; ejecuta las acciones y su POST directo dentro del servidor Next.js y navegador. Mantiene server-only en el consumidor y respeta las fronteras del runtime.
- **Intentos fallidos**: cambia la forma de importar la acción con la misma condición y vuelve a cargar la dependencia incompatible.
