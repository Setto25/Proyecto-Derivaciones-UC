# Documentacion tecnica — Proyecto Derivaciones

## Objetivo del sistema

Componente del desafio tecnico individual de Talento UC CHRISTUS · Desarrollo de software con IA (Problema 6: Derivaciones, clasificar y priorizar con IA). Lee derivaciones medicas ficticias en texto libre desde atencion primaria, oculta datos personales inventados antes de procesar, propone especialidad (lista cerrada de 6), urgencia (Urgente, Preferente, Regular o Revision humana), explicacion de hasta 30 palabras citando al menos un dato del texto y marca de confianza, sin clasificar nunca una derivacion Urgente como Regular, con respaldo automatico a regla simple y evaluacion reproducible contra 40 casos etiquetados (y exportacion completa para las 120 filas). Usuarios: gestora de derivaciones, medico revisor, responsable de privacidad y jefatura.

## Arquitectura vigente

- Priorizar simplicidad, modularidad, separacion de responsabilidades, seguridad, mantenibilidad, reproducibilidad y evaluacion objetiva proporcionales a un desafio de 4 a 6 horas.
- Ejecutar ocultamiento de PII de forma obligatoria antes de cualquier clasificacion o llamada externa y auditar cada fila antes de exportarla; prohibido filtrar datos personales en salidas o prompts.
- Centralizar reglas de privacidad, especialidades, urgencias y proveedores LLM en archivos YAML externos en `configuracion/`, siendo la única fuente de la verdad compartida entre baseline, LLM, validadores y capa de seguridad (`privacidad.yaml` nunca se envía al LLM).
- Unificar la integración con proveedores de IA (`gemini` activo por defecto, `openai`, `deepseek`, `ollama` y `simulado`) mediante protocolo OpenAI-compatible referenciando variables de entorno desde `.env`.
- Conservar el entregable desacoplado y ejecutable sin depender de agent-framework.

## Tecnologias decididas

- **Lenguaje y gestor:** Python `3.13.7` (`requires-python >= 3.11`) con `uv 0.13.1`, `pyproject.toml` y `uv.lock`.
- **Ejecución:** `pydantic==2.14.4`, `httpx==0.29.0`, `pyyaml==6.0.5`, `python-dotenv==1.2.4`.
- **Calidad y tipado:** `pytest==9.2.0` (`testpaths = ["pruebas"]`, `addopts = "-v"`), `ruff==0.17.7` y `mypy==2.5.0` (`strict = true`).

## Componentes implementados

### 1. Configuración externa en YAML (`configuracion/`)
- `configuracion/privacidad.yaml`: política de entrada (`longitud_minima_util: 15`, `bloquear_si_identificador_residual: true`), política de salida (`verificar_fila_antes_exportar: true`, `registrar_valores_originales: false`), 7 reglas ordenadas de reemplazo PII y 4 patrones independientes de auditoría residual.
- `configuracion/especialidades.yaml`: catálogo cerrado extensible de 6 especialidades (`Cardiología`, `Traumatología`, `Dermatología`, `Gastroenterología`, `Salud mental`, `Otra`). Tras el EDA sobre los 40 controles vs. los 80 sin etiqueta, separa alcance clínico general por sistema (`descripcion`), `examenes_asociados` y `reglas_red_asistencial`, junto con señales explícitas y `palabras_clave_baseline` depuradas para el clasificador de respaldo.
- `configuracion/urgencias.yaml`: niveles oficiales (`Urgente`, `Preferente`, `Regular`, `Revisión humana`), criterios generales de descarte (`exclusiones` en `Regular`), `umbral_confianza_revision: 0.70`, `max_palabras_explicacion: 30`, `prefijo_respaldo: "[Respaldo]"`, marcadores de negación y señales críticas deterministas de seguridad.
- `configuracion/llm.yaml`: único punto de configuración del proveedor (`proveedor_activo: "deepseek"`, `deepseek-chat`) y perfiles `gemini` (`gemini-4-hydrogen`, tarifa oficial `$0.75 / $3.75`), `openai`, `ollama` (`qwen3:4b-instruct-2507-q4_K_M`) y `simulado` con tarifas por millón de tokens y nombres de variables de entorno (sin secretos literales).

### 2. Modelos y validador *fail-fast* (`src/derivaciones/modelos.py`, `validador_configuracion.py`)
- Modelos Pydantic v2 inmutables (`ConfigDict(extra="forbid", frozen=True)`) para los 4 YAML y las estructuras del flujo (`DerivacionEntrada`, `ResultadoAnonimizacion`, `PropuestaClasificacion`, `RegistroSalidaCSV`).
- `DefinicionEspecialidad` soporta `examenes_asociados` y `reglas_red_asistencial` opcionales.
- `cargar_configuracion(Path)` valida sintaxis YAML, compilación de regex, unicidad y coherencia de catálogos y ausencia de secretos literales en `variable_api_key`.
- Pruebas asociadas: `pruebas/test_modelos.py` (8 casos), `pruebas/test_validador_configuracion.py` (10 casos).

### 3. Privacidad (`src/derivaciones/anonimizador.py`)
- `AnonimizadorPrivacidad` aplica `anonimizar()` en orden determinista, verifica longitud útil y ausencia de PII residual antes de habilitar la clasificación, y ejecuta `verificar_fila_salida()` previo a exportar cada fila CSV.
- Pruebas asociadas: `pruebas/test_anonimizador.py` (9 casos, incluyendo auditoría sobre las 120 filas de `documentos UC/derivaciones.csv`).

### 4. Clasificadores (`clasificador_reglas.py`, `adaptador_llm.py`, `clasificador_ia.py`)
- `ClasificadorReglas`: línea base por palabras clave simples y modo respaldo marcado con `[Respaldo]`, dirigido exclusivamente por `especialidades.yaml` y `urgencias.yaml`. Pruebas: `pruebas/test_clasificador_reglas.py` (6 casos).
- `AdaptadorOpenAICompatible` y `AdaptadorSimulado` (`adaptador_llm.py`): interfaz única `AdaptadorLLM` vía `POST /chat/completions`, reintentos configurables en HTTP transitorios (`429/5xx`), lectura de tokens y modo simulado offline. Pruebas: `pruebas/test_adaptador_llm.py` (7 casos).
- `ClasificadorIA` (`clasificador_ia.py`): `SYSTEM_PROMPT` sin categorías fijas (con protección contra *prompt injection* en `TEXTO_DERIVACION`, manejo de negaciones y evaluación de niveles intermedios), inyección dinámica de `descripcion`, `examenes_asociados`, `reglas_red_asistencial`, criterios y `exclusiones` de urgencia desde YAML, barrera bloqueante `ErrorPrivacidadSaliente` y parseo JSON estricto. Pruebas: `pruebas/test_clasificador_ia.py` (9 casos).

### 5. Validación, confianza objetiva, seguridad y orquestación (`validador_respuesta.py`, `capa_seguridad.py`, `orquestador.py`)
- `ValidadorRespuesta`: comprueba que especialidad y urgencia existan en los YAML vigentes (sin hacer eco de valores rechazados), longitud ≤ 30 palabras, cita literal contigua de ≥ 2 palabras con término clínico (respaldo por término único), preservación del contexto de negación y calcula la confianza objetiva unificada (`calcular_confianza_objetiva`) en 3 dimensiones clínicas (`0.25` suficiencia + `0.40` pertinencia de especialidad + `0.35` coherencia de urgencia) con razón auditable idéntica para LLM y baseline. Pruebas: `pruebas/test_validador_respuesta.py` (9 casos).
- `CapaSeguridad`: ante validación fallida, señales críticas no negadas propuestas como `Regular` o `confianza < 0.70`, promueve la propuesta a `Revisión humana` registrando el motivo (incluyendo `detalle_confianza`) y conservando la marca `[Respaldo]` si corresponde. Pruebas: `pruebas/test_capa_seguridad.py` (7 casos).
- `OrquestadorClasificacion`: ejecuta compuerta de entrada (incluyendo textos vacíos o solo-PII) → IA (con fallback automático a `ClasificadorReglas`) → `ValidadorRespuesta` + confianza objetiva → `CapaSeguridad` → `verificar_fila_salida` → validación contra configuración, con `callback_progreso` opcional libre de PII. Pruebas: `pruebas/test_orquestador.py` (5 casos) y `pruebas/test_casos_ambiguos_vacios.py` (2 casos E2E sobre `pruebas/casos_ambiguos_vacios.csv`).

### 6. Evaluación y CLI (`evaluador.py`, `cli.py`)
- `evaluador.py`: calcula exactitud, macro-F1 sobre clases activas, *recall* exacto y seguro de urgentes, errores críticos (`Urgente -> Regular`), tasa de `Revisión humana`, desglose automático por tipo de derivación (`analisis_por_tipo_*`), `auditoria_confianza`, sanitización de `motivos_revision` y `auditoria_confianza` contra PII en informes JSON/Markdown, comparación contra baseline aislado (con nota operativa respecto al respaldo con `CapaSeguridad`) y costos en USD según `llm.yaml`. Pruebas: `pruebas/test_evaluador.py` (6 casos).
- `cli.py`: ejecuta el pipeline completo cargando `.env`, imprime progreso por derivación en consola sin PII (`--sin-progreso` disponible), exporta `salidas/salida.csv` (120 filas, 5 columnas oficiales) y persiste reportes duales `salidas/reporte_evaluacion.json` y `salidas/reporte_evaluacion.md` (`formatear_reporte_markdown`) para auditoría automatizada y revisión humana. Pruebas: `pruebas/test_cli.py` (5 casos).

### 7. Puertas de validación (`contrato_validacion.json`)
- Contrato versión 2 sobre módulo único `.` (`derivaciones`) con 3 puertas bloqueantes:
  - `pruebas-derivaciones` (`unitarias`): `uv run pytest -v` (83 casos)
  - `lint-derivaciones` (`lint`): `uv run ruff check src pruebas`
  - `tipos-derivaciones` (`tipos`): `uv run mypy src pruebas`

## Regla de mantenimiento

Este documento describe solo componentes comprobados. Cada cambio de arquitectura debe actualizar contratos, rutas, ejecucion y pruebas relacionadas. Las puertas por modulo se declaran en `contrato_validacion.json`; los contratos verticales propios del dominio se registran como comandos de tipo `integracion`, `e2e`, `schema` o `contrato`.

La integridad estatica del repositorio se comprueba con `scripts/validar_integridad_proyecto.py`; las pruebas ejecutables se comprueban con `scripts/validar_cierre_tarea.py`.

El contrato de validación v2 declara capacidades y ámbito; añade tipos, seguridad, dependencias, compatibilidad, reproducibilidad y externas cuando correspondan. Mantiene lectura v1 con mínimos observados visibles; no permite retirar una puerta requerida para cerrar. La matriz de riesgos relaciona cada invariante con sus controles y pruebas. El registro de incidencias conserva causas comprobadas e hipótesis sin secretos. Las pruebas controladas y la evidencia externa mantienen resultados separados.

La versión 0.2.0-alpha.24 conserva el esquema v1/v2 y añade evidencia positiva de casos en las puertas de pruebas. Reconoce resúmenes de unittest, pytest y Node; registra casos ejecutados, fallidos y omitidos. Un ejecutor personalizado emite una sola línea `RESULTADO_PRUEBAS_JSON:{"version_resultado":1,"ejecutadas":5,"fallidas":0,"omitidas":0}` después de sus aserciones y limpieza. El contador corresponde a casos reales; el formato requiere control independiente del ejecutor y no autentica una afirmación. Cero casos ejecutados, todos omitidos, salida arbitraria o contadores contradictorios bloquean. Cada módulo ejecutable descubierto aparece en el contrato; un módulo Python, Flutter, firmware, Rust, Go o CMake omitido bloquea también la CI estática.
