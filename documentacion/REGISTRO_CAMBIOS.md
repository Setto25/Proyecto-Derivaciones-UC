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

---

### 2026-12-18 — Cierre Pipeline Completo, Experimentacion Multi-Modelo, EDA y Mejora de Generalizacion

**Hito:** Pipeline completo (Pasos 4–7), corridas comparativas en vivo, EDA sobre 40 vs. 80 derivaciones y rediseño generalizable de `especialidades.yaml`

**Archivos modificados y creados:**

- `src/derivaciones/clasificador_reglas.py` — clasificador baseline y modo respaldo marcado `[Respaldo]`.
- `src/derivaciones/adaptador_llm.py` — adaptador único OpenAI-compatible (Gemini, OpenAI, DeepSeek, Ollama) y `AdaptadorSimulado`.
- `src/derivaciones/clasificador_ia.py` — `SYSTEM_PROMPT_GENERICO` v2 (anti *prompt injection*, descarte jerárquico, conservación de negaciones, categoría residual) e inyección dinámica de `descripcion`, `examenes_asociados` y `reglas_red_asistencial`.
- `src/derivaciones/validador_respuesta.py`, `src/derivaciones/capa_seguridad.py`, `src/derivaciones/orquestador.py` — validación de categorías y cita textual, capa determinista (`Urgente -> Regular = 0`) y `callback_progreso` sin PII.
- `src/derivaciones/evaluador.py`, `src/derivaciones/cli.py` — cálculo de métricas/costos, comparación contra baseline, CLI reproducible con indicador de avance en vivo y `--sin-progreso`.
- `src/derivaciones/modelos.py`, `configuracion/especialidades.yaml`, `configuracion/llm.yaml` — soporte de `examenes_asociados` y `reglas_red_asistencial`; desacoplamiento generalizable de `especialidades.yaml`.
- `pruebas/` — agregadas `test_clasificador_reglas.py`, `test_adaptador_llm.py`, `test_clasificador_ia.py`, `test_validador_respuesta.py`, `test_capa_seguridad.py`, `test_orquestador.py`, `test_evaluador.py`, `test_cli.py`, y desacopladas las aserciones de modelo/tarifa respecto de `llm.yaml` (74 casos totales).

**Proceso de busqueda de mejora, EDA y decisiones tomadas:**

- **Problema detectado sin diccionario oficial de signos/sintomas:** los archivos oficiales de UC (`documentos UC/guia_urgencia.md`) solo fijan los 6 nombres cerrados de especialidad, sin entregar un diccionario oficial de signos, sintomas ni examenes por especialidad. En las primeras corridas reales surgieron desvíos puntuales (`DER-011` inconsistente en `gemini-3.1-flash-lite`; `DER-096` y `DER-055` inconsistentes en `gemini-4-hydrogen` v1; y `especialidades.yaml` v1 estaba sobreajustado a frases concretas de los 40 casos, perdiendo generalización).
- **Analisis EDA ejecutado sobre las 120 derivaciones (`documentos UC/derivaciones.csv` y `etiquetas.csv`):**
  1. Se aislaron los nucleos clinicos retirando las 13 frases administrativas de relleno y la PII en las 40 derivaciones etiquetadas, inventariando signos/sintomas afirmados, negados (ej. `sin dolor de pecho`, `sin pérdida de fuerza`, `sin sangrado`, `sin ideas de hacerse daño`), examenes (`ecocardiograma`, `electrocardiograma`, `resonancia`, `hemoglobina baja`, `colonoscopía`, `kinesiología`) y destinos explicitos (`5/5` casos en `Otra`).
  2. Se compararon esos 40 nucleos contra las 80 derivaciones sin etiqueta: las 40 etiquetadas representan exactamente **40 plantillas clinicas unicas**, y las 80 sin etiqueta contienen exactamente **2 copias de cada plantilla** (`63/80 = 78,8 %` identicas palabra por palabra; `17/80 = 21,2 %` con variacion menor de tiempo/lateralidad; `0/80` cuadros ineditos).
  3. **Conclusion metodologica del EDA:** dentro del desafio los 40 controles extrapolan al 100 % de los 80 casos, pero **memorizar esos 40 casos no generaliza a derivaciones clinicas reales externas**. Por ello se determino no inflar diccionarios cerrados ni sobreajustar `urgencias.yaml` (que se mantuvo intacto como regla oficial de UC).
- **Mejoras determinadas e implementadas:**
  1. **Rediseno de `configuracion/especialidades.yaml`:** `descripcion` paso a definir alcance clinico amplio por sistema/organo; se separaron explicitamente `examenes_asociados` y `reglas_red_asistencial` (transparentando convenciones de red como *aptitud deportiva -> Cardiología* y *columna con deficit -> Traumatología*); se ampliaron destinos frecuentes en `Otra` (`neurología`, `urología`, `ginecología`, `broncopulmonar`); se eliminaron reglas fragiles del baseline (`"170/100"`, `"posoperatorio"` generico) y se dejaron sintomas ambiguos compartidos (`sangrado`, `mareos`, `fiebre`) al analisis contextual del LLM.
  2. **Mejora de `SYSTEM_PROMPT_GENERICO` (v2):** redactado por el usuario para tratar `TEXTO_DERIVACION` solo como datos (defensa contra *prompt injection*), evaluar urgencias jerarquicamente, conservar negaciones en la cita literal y derivar a `Revisión humana` ante falta de evidencia o duda.
  3. **Indicador de avance CLI sin PII y desacoplamiento de pruebas:** progreso por derivacion en consola (`[  1/120]`) sin exponer textos ni PII, y pruebas unitarias desacopladas del nombre de modelo/tarifas de `llm.yaml`.
  4. **Calibracion objetiva de confianza:** se evaluo usar confianza compuesta/auto-consistencia y se decidio dejarla diferida fuera del MVP para documentarla como evolucion futura en `README.md`.

**Pruebas, corridas reales y verificaciones (directorio: `D:\PROYECTOS\Challenge UC\Proyecto-Derivaciones`):**

- `uv run pytest -v` → codigo `0`, **74 passed** en `2.50s` (`ejecutadas: 74, fallidas: 0, omitidas: 0` distribuidas en 12 archivos de prueba en `pruebas/`).
- `uv run ruff check src pruebas` → codigo `0`, `All checks passed!`.
- `uv run mypy src pruebas` → codigo `0`, `Success: no issues found in 24 source files`.
- `uv run python scripts/validar_cierre_tarea.py . --solo-verificaciones --salida-evidencia documentacion/EVIDENCIA_CIERRE.json` → codigo `0`, `Prevalidacion aprobada.`.
- **Corridas reales observadas sobre las 120 derivaciones (previas al rediseno de `especialidades.yaml`):**
  - `gemini-3.1-flash-lite` (v1): Acc esp `100 %`, Acc urg `100 %`, `Urg->Reg: 0`, fugas PII `0`, `0` fallbacks, US\$ `0,0238` (`0,000199`/deriv.), 1 inconsistencia en las 80 (`DER-011` → `Otra`).
  - `gemini-4-hydrogen` (estres por cuota): `93/120` fallbacks, Acc esp `100 %`, Acc urg `40 %`, **`Urg->Reg: 0`**, `18` a `Revisión humana` con `[Respaldo]`, fugas PII `0`.
  - `gemini-4-hydrogen` (pago v1): `0` fallbacks, Acc esp `100 %`, Acc urg `97,50 %` (`DER-096`), `Urg->Reg: 0`, fugas PII `0`, US\$ `0,2657`.
  - `gemini-4-hydrogen` (pago v2 con prompt nuevo): `0` fallbacks, Acc esp `97,50 %`, Acc urg `95,00 %`, `Urg->Reg: 0`, `3/3` consistencia en `DER-001/011/057` (`Revisión humana`), `40/40` arquetipos consistentes en las 120, US\$ `0,2945`.
  - `gemini-3.1-flash-lite` (v2 con prompt nuevo): `0` fallbacks, Acc esp `100 %`, Acc urg `100 %`, `Urg->Reg: 0`, `1` desvío por límite de 30 palabras (`DER-051` a `Revisión humana`), US\$ `0,0266` (`0,000222`/deriv.).
  - Baseline reglas: Acc esp `100 %`, Acc urg `60 %`, **`Urg->Reg: 6`**.

**Cobertura:**

- Declarada mediante `contrato_validacion.json` (`pruebas-derivaciones`, `lint-derivaciones`, `tipos-derivaciones`) con las tres puertas `APROBADO`.

**Pendiente para la siguiente sesion:**

- Re-ejecutar opcionalmente Gemini y/o DeepSeek con el nuevo `especialidades.yaml` generalizable, generar `salidas/salida.csv` definitivo, redactar `README.md` y ejecutar el cierre final del MVP (Paso 8).

---

### 2026-12-18 — Cierre Final MVP (Paso 8: Exclusiones, Confianza Objetiva Unificada, 3 Bonus, Comparativa Final Multi-Proveedor y README.md)

**Hito:** Entrega final del MVP completada y verificada (Pasos 1–8 y los 3 bonus de la rúbrica)

**Archivos modificados y creados:**

- `README.md` — entregable principal desacoplado de `agent-framework` con aviso no clínico (R7), arquitectura YAML + doble barrera PII, instalación/ejecución reproducible (nube, Ollama local y simulado), metodología y tabla comparativa multi-proveedor, nota explícita sobre baseline aislado vs. respaldo con `CapaSeguridad`, análisis de errores por tipo de derivación, 5 ejemplos reales explicados, resultados en casos ambiguos/vacíos, costos oficiales y límites honestos.
- `configuracion/urgencias.yaml`, `configuracion/llm.yaml` — incorporadas `exclusiones` generales en `Regular` para evitar rebajar dolor persistente con irradiación o síntomas activos solo por negación parcial; actualizados `proveedor_activo: "deepseek"`, `ollama` (`qwen3:4b-instruct-2507-q4_K_M`, `timeout_segundos: 120`) y tarifas oficiales vigentes (`gemini-4-hydrogen`: `$0.75 / $3.75`).
- `src/derivaciones/clasificador_ia.py` — renombrado `SYSTEM_PROMPT_GENERICO` a `SYSTEM_PROMPT`, reforzada la evaluación de negaciones, exclusiones y niveles intermedios (evitando saltar de *"sin señales de alarma"* directo a `Regular`).
- `src/derivaciones/modelos.py`, `src/derivaciones/validador_respuesta.py`, `src/derivaciones/capa_seguridad.py`, `src/derivaciones/orquestador.py`, `src/derivaciones/evaluador.py`, `src/derivaciones/cli.py` — fórmula objetiva unificada de pertinencia clínica (3 dimensiones: `0.25` suficiencia + `0.40` pertinencia de especialidad + `0.35` coherencia de urgencia) con razón auditable (`detalle_confianza` y `auditoria_confianza` en `reporte_evaluacion.json`), desglose automático `analisis_por_tipo_*` y soporte de textos vacíos en CSV delegados a compuerta.
- `pruebas/casos_ambiguos_vacios.csv`, `pruebas/etiquetas_ambiguos_vacios.csv`, `pruebas/test_casos_ambiguos_vacios.py`, `pruebas/test_validador_respuesta.py`, `pruebas/test_evaluador.py`, `pruebas/test_clasificador_ia.py`, `pruebas/test_adaptador_llm.py`, `pruebas/test_validador_configuracion.py` — cobertura TDD ampliada a **80 pruebas** desacopladas del proveedor activo.

**Decisiones tomadas:**

- **Fórmula objetiva unificada de confianza:** reemplazada la autocalificación subjetiva del LLM y las constantes del baseline por una única escala determinista de pertinencia clínica en 3 dimensiones (`0.25 + 0.40 + 0.35 = 1.00`), dejando la cita textual como compuerta binaria obligatoria en `ValidadorRespuesta`.
- **Reportes JSON propios para auditoría:** mantenido `salidas/salida.csv` estrictamente en 5 columnas (R1 / `formato_salida.md`) mientras `salidas/reporte_evaluacion.json` persiste `auditoria_confianza`, `motivos_revision`, `analisis_por_tipo_*` y costos.
- **Evaluación multi-proveedor completa:** comparados bajo el código final `deepseek/deepseek-chat` (`100 %` / `100 %`), `gemini/gemini-4-hydrogen` (`100 %` / `100 %`), `gemini/gemini-3.1-flash-lite` (`100 %` / `97,5 %`, 0 clínicos), `ollama/qwen3:4b-instruct-2507-q4_K_M` (`90 %` / `85 %` en 120 y `6/6` en ambiguos/vacíos, `US$ 0.00`), `simulado` (`100 %` / `75 %`, `US$ 0.00`), `Baseline + CapaSeguridad` (caída total 126/126: `0 Urg->Reg`) y baseline aislado (`60 %` urg, `6 Urg->Reg`).

**Pruebas y verificaciones ejecutadas (directorio: `D:\PROYECTOS\Challenge UC\Proyecto-Derivaciones`):**

- `uv run pytest -v` → código `0`, **80 passed** en `5.047s` (`ejecutadas: 80, fallidas: 0, omitidas: 0`).
- `uv run ruff check src pruebas` → código `0`, `All checks passed!`.
- `uv run mypy src pruebas` → código `0`, `Success: no issues found in 25 source files`.
- Auditoría programática de `salidas/salida.csv`: 120 filas únicas, 5 columnas exactas, 0 fugas PII, 0 categorías inválidas, 0 explicaciones > 30 palabras, 0 filas sin cita textual.
- `uv run python scripts/validar_cierre_tarea.py . --solo-verificaciones --salida-evidencia documentacion/EVIDENCIA_CIERRE.json` → código `0`, `Prevalidacion aprobada.`.

**Cobertura:**

- Declarada mediante `contrato_validacion.json` (`pruebas-derivaciones`, `lint-derivaciones`, `tipos-derivaciones`) con las tres puertas `APROBADO`.

**Pendiente para la siguiente sesion:**

- Ninguno; MVP listo para entrega del desafío UC CHRISTUS AI Build Day.

---

### 2026-12-18 — Refinamiento final de entregable (`README.md`) y reporte legible en Markdown (`reporte_evaluacion.md`)

**Hito:** Incorporación de reporte de evaluación legible para humanos y revisión editorial/técnica integral de `README.md`

**Archivos modificados y creados:**

- `src/derivaciones/evaluador.py`, `src/derivaciones/cli.py`, `pruebas/test_cli.py` — incorporada función `formatear_reporte_markdown(reporte)` que genera automáticamente `salidas/reporte_evaluacion.md` en paralelo a `salidas/reporte_evaluacion.json`, con prueba automatizada verificando ambas salidas.
- `salidas/reporte_evaluacion.md` — informe legible generado desde `salidas/reporte_evaluacion.json` con tablas comparativas, desglose por patrón clínico, motivos de revisión y auditoría de confianza de las 120 derivaciones.
- `README.md` — reescrito en tercera persona formal conforme al perfil estilístico del usuario (`framework-redaccion-v2`), integrando adaptador agnóstico (`AdaptadorLLM`), flujo refinado (compuerta vs. `CapaSeguridad` y doble rol Baseline/Respaldo), justificación de arquitectura modular, explicación de Macro-F1 (0–1), tabla y gráfico Antes vs. Después, tabla de errores con hipótesis de causa raíz, apartado explícito de R7 y proyección clínica con RAG/protocolos institucionales/módulo de pertinencia y nodo de derivación.

**Pruebas y verificaciones ejecutadas (directorio: `D:\PROYECTOS\Challenge UC\Proyecto-Derivaciones`):**

- `uv run pytest -v` → código `0`, **80 passed** en `2.773s`.
- `uv run ruff check src pruebas` → código `0`, `All checks passed!`.
- `uv run mypy src pruebas` → código `0`, `Success: no issues found in 25 source files`.
- `uv run python scripts/validar_cierre_tarea.py . --solo-verificaciones --salida-evidencia documentacion/EVIDENCIA_CIERRE.json` → código `0`, `Prevalidacion aprobada.`.

**Cobertura:**

- Declarada mediante `contrato_validacion.json` con las tres puertas `APROBADO`.

**Pendiente para la siguiente sesion:**

- Ninguno; entregable final revisado y cerrado.

---

### 2026-12-18 — Endurecimiento de privacidad en informes JSON/Markdown y organización de `salidas/`

**Hito:** Cierre de ruta de posible fuga PII desde valores rechazados del LLM hacia `reporte_evaluacion.{json,md}` y depuración de carpeta de entregas

**Archivos modificados:**

- `src/derivaciones/validador_respuesta.py` — eliminado el eco literal de valores crudos rechazados en `especialidad` y `urgencia` dentro de `motivos_error`.
- `src/derivaciones/evaluador.py` — sanitizados y auditados `motivos_revision` y `auditoria_confianza` con `AnonimizadorPrivacidad` antes de persistir informes JSON y Markdown.
- `pruebas/test_evaluador.py` — añadida prueba `test_informes_json_y_markdown_no_filtran_pii_desde_valores_rechazados_del_llm` (**81 pruebas** totales).
- `README.md`, `.env.ejemplo`, `salidas/` — actualizada descripción del control de privacidad de salida (CSV + informes) y conteo de pruebas (`81`); descomentado `DEEPSEEK_API_KEY` en `.env.ejemplo`; movidos 29 archivos experimentales a `salidas/experimentos/`.

**Pruebas y verificaciones ejecutadas (directorio: `D:\PROYECTOS\Challenge UC\Proyecto-Derivaciones`):**

- `uv run pytest -v` → código `0`, **81 passed** en `5.842s`.
- `uv run ruff check src pruebas` → código `0`, `All checks passed!`.
- `uv run mypy src pruebas` → código `0`, `Success: no issues found in 25 source files`.
- `uv run python scripts/validar_cierre_tarea.py . --solo-verificaciones --salida-evidencia documentacion/EVIDENCIA_CIERRE.json` → código `0`, `Prevalidacion aprobada.`.

**Cobertura:**

- Declarada mediante `contrato_validacion.json` con las tres puertas `APROBADO`.

**Pendiente para la siguiente sesion:**

- Ninguno; entregable blindado y listo para envío.

---

### 2026-12-18 — Endurecimiento de validación de cita literal y contexto de negación (CA3)

**Hito:** Cierre de observación de revisión sobre permisividad de la verificación de cita textual en `ValidadorRespuesta`

**Archivos modificados:**

- `src/derivaciones/validador_respuesta.py` — endurecido `_contiene_cita_textual` para exigir fragmento literal contiguo de ≥ 2 palabras con contenido clínico en respuestas del LLM (conservando coincidencia por término único en modo respaldo/textos breves) e incorporado `_conserva_contexto_negacion` para rechazar explicaciones que afirmen síntomas únicamente negados en el texto original.
- `pruebas/test_validador_respuesta.py` — agregadas 2 pruebas nuevas (`test_rechaza_explicacion_con_una_sola_palabra_aislada_y_hallazgo_inventado` y `test_rechaza_explicacion_que_omite_negacion_de_sintoma_citado`), llevando la suite a **83 pruebas**.
- `README.md` — actualizado el conteo de pruebas (`83`).

**Pruebas y verificaciones ejecutadas (directorio: `D:\PROYECTOS\Challenge UC\Proyecto-Derivaciones`):**

- `uv run pytest -v` → código `0`, **83 passed** en `2.927s`.
- `uv run ruff check src pruebas` → código `0`, `All checks passed!`.
- `uv run mypy src pruebas` → código `0`, `Success: no issues found in 25 source files`.
- Verificación de las 120 filas de `salidas/salida.csv` contra el nuevo validador endurecido: `0` fallos de fragmento contiguo y `0` fallos de negación.

**Cobertura:**

- Declarada mediante `contrato_validacion.json` con las tres puertas `APROBADO`.

**Pendiente para la siguiente sesion:**

- Ninguno; entregable final verificado.
