# Registro de cambios — Proyecto Derivaciones

Se agrega una entrada por sesion de trabajo y se conserva el historial propio del proyecto. El historial interno de `agent-framework` no forma parte de este registro.

---

## 2026-12-16 — Inicializacion desde agent-framework 0.2.0-alpha.34

**Hito:** Base del proyecto creada

**Implementado:**

- Se inicializo la memoria operativa y la documentacion base.
- Se creo `.env` desde `.env.ejemplo` con proteccion de Git.
- Se incorporo la puerta estatica `scripts/validar_integridad_proyecto.py` y su flujo de GitHub.
- Se distribuyo la base comercial y una semilla vacía para un futuro objetivo de ventas; su aplicación depende del alcance y no acredita un panel implementado.
- Se instalaron estas Skills:

- `cerrar-modulo`
- `lecciones-aprendidas`
- `optimizar-contexto`
- `probar-e2e`

**Verificacion:**

- El inicializador termino sin errores.
- `.estado-plantilla.json` registro la version y la seleccion de Skills.

**Siguiente paso:**

- Revisar los archivos oficiales de UC CHRISTUS (y el documento de contexto previo si se incorpora), identificar restricciones y ambiguedades reales en los datos y presentar una propuesta de estructura, tecnologias, arquitectura y plan de trabajo para aprobacion antes de implementar el clasificador.

---

## Plantilla para entradas futuras

### AAAA-MM-DD — Agente — Resumen breve

**Hito:** Identificador del hito

**Archivos modificados:**

- `ruta/archivo.ext` — cambio comprobado

**Decisiones tomadas:**

- Decision y fundamento breve

**Pruebas:**

- Comando, directorio, codigo de salida y resultado. Una afirmacion textual no se registra como evidencia.

**Cobertura:**

- Declarada mediante `contrato_validacion.json` o inferida conservadoramente.

**Pendiente para la siguiente sesion:**

- Tarea concreta

---

### 2026-12-16 — Cierre Bloque Base (Pasos 1 a 3: Datos oficiales, Configuracion YAML, Modelos, Validador y Anonimizador PII)

**Hito:** Bloque Base de configuracion externa y privacidad cerrado

**Archivos modificados y creados:**

- `documentos UC/` (`derivaciones.csv`, `etiquetas.csv`, `guia_urgencia.md`, `formato_salida.md`, `LEEME.txt`) — incorporacion de los 5 archivos oficiales del desafio UC CHRISTUS.
- `pyproject.toml`, `uv.lock`, `contrato_validacion.json`, `.env.ejemplo` — entorno `uv` con Python 3.13.7, contrato de validacion v2 y plantilla de variables sin secretos.
- `configuracion/privacidad.yaml`, `configuracion/especialidades.yaml`, `configuracion/urgencias.yaml`, `configuracion/llm.yaml` — configuracion modular en YAML como unica fuente de la verdad.
- `src/derivaciones/__init__.py`, `src/derivaciones/modelos.py`, `src/derivaciones/validador_configuracion.py`, `src/derivaciones/anonimizador.py` — contratos Pydantic, cargador *fail-fast* de YAML y anonimizador PII con compuertas de entrada y salida.
- `pruebas/__init__.py`, `pruebas/test_modelos.py`, `pruebas/test_validador_configuracion.py`, `pruebas/test_anonimizador.py` — suite TDD de 26 casos automatizados.

**Decisiones tomadas:**

- **Configuracion modular en YAML:** se definieron `privacidad.yaml`, `especialidades.yaml`, `urgencias.yaml` y `llm.yaml` como unica fuente de la verdad para LLM, clasificador baseline, validadores y capa de seguridad, evitando fijar categorias en el `system_prompt` y manteniendo `privacidad.yaml` fuera de llamadas externas.
- **Proveedor LLM unico y configurable:** se adopto un adaptador OpenAI-compatible con `gemini` (`gemini-2.5-flash`) como `proveedor_activo` por defecto en `llm.yaml`, soportando tambien `openai`, `deepseek`, `ollama` y `simulado`, referenciando variables de entorno desde `.env` sin secretos literales.
- **Alcance de salida:** `salidas/salida.csv` exportara las 120 derivaciones y el evaluador comparara contra las 40 derivaciones etiquetadas de `documentos UC/etiquetas.csv`.
- **Dinamica TDD y estilo:** se adoptaron paradas explicitas Rojo/Verde para que el usuario ejecute las pruebas manualmente paso a paso, y se incorporaron docstrings y comentarios inline (`# ...`) en español y en tercera persona del singular en todo el codigo y pruebas.
- **Decision de evaluacion visual directa sobre `derivaciones.csv`:** ademas de las pruebas automatizadas, el usuario decidio inspeccionar visualmente en terminal el antes y despues de la anonimizacion sobre las filas con PII real de `documentos UC/derivaciones.csv` como verificacion humana complementaria.
- **Ajuste de salida de `pytest` para puerta de cierre:** se cambio `addopts = "-q"` por `"-v"` en `pyproject.toml` y `contrato_validacion.json` para evitar el doble silenciamiento (`-qq`) que ocultaba la linea de resumen final esperada por `scripts/contrato_validacion.py`.

**Pruebas y verificaciones ejecutadas (directorio: `D:\PROYECTOS\Challenge UC\Proyecto-Derivaciones`):**

- `pruebas/test_modelos.py`: 8 casos (contratos de entrada/salida CSV, limite de 30 palabras, rango de confianza `[0, 1]` y validacion contra catalogo YAML ampliado).
- `pruebas/test_validador_configuracion.py`: 9 casos (carga de los 4 YAML reales, rechazo de regex invalida, defaults inexistentes, proveedor desconocido, posibles secretos literales en `variable_api_key` y archivo faltante).
- `pruebas/test_anonimizador.py`: 9 casos (ocultamiento de correo, RUT con DV invalido, telefono y nombre; preservacion de texto y cifras clinicas; extensibilidad desde `privacidad.yaml`; compuertas por texto insuficiente o identificador residual; auditoria de cero fugas sobre las 120 filas de `documentos UC/derivaciones.csv`; control de privacidad previo a exportar CSV).
- `uv run pytest -v` → codigo `0`, **26 passed** en `0.50s` (`ejecutadas: 26, fallidas: 0, omitidas: 0`).
- `uv run ruff check src pruebas` → codigo `0`, `All checks passed!`.
- `uv run mypy src pruebas` → codigo `0`, `Success: no issues found in 8 source files`.
- `uv run python scripts/validar_cierre_tarea.py . --solo-verificaciones --salida-evidencia documentacion/EVIDENCIA_CIERRE.json` → codigo `0`, `Prevalidacion aprobada.`.
- Inspeccion visual complementaria acordada sobre las 10 filas con PII de `documentos UC/derivaciones.csv` mediante `AnonimizadorPrivacidad.anonimizar()`.

**Cobertura:**

- Declarada mediante `contrato_validacion.json` (`pruebas-derivaciones`, `lint-derivaciones`, `tipos-derivaciones`) con las tres puertas `APROBADO`.

**Pendiente para la siguiente sesion:**

- Paso 4 (TDD): redactar las pruebas de `pruebas/test_clasificador_reglas.py` (Parada Rojo) para que el usuario las ejecute antes de implementar `src/derivaciones/clasificador_reglas.py`.
