# Documentacion tecnica — Proyecto Derivaciones

## Objetivo del sistema

Componente del desafio tecnico individual AI Build Day de UC CHRISTUS (Problema 6: Derivaciones, clasificar y priorizar con IA). Lee derivaciones medicas ficticias en texto libre desde atencion primaria, oculta datos personales inventados antes de procesar, propone especialidad (lista cerrada de 6), urgencia (Urgente, Preferente, Regular o Revision humana), explicacion de hasta 30 palabras citando al menos un dato del texto y marca de confianza, sin clasificar nunca una derivacion Urgente como Regular, con respaldo automatico a regla simple y evaluacion reproducible contra 40 casos etiquetados (y exportacion completa para las 120 filas). Usuarios: gestora de derivaciones, medico revisor, responsable de privacidad y jefatura.

## Arquitectura vigente

- Priorizar simplicidad, modularidad, separacion de responsabilidades, seguridad, mantenibilidad, reproducibilidad y evaluacion objetiva proporcionales a un desafio de 4 a 6 horas.
- Ejecutar ocultamiento de PII de forma obligatoria antes de cualquier clasificacion o llamada externa y auditar la fila antes de exportarla; prohibido filtrar datos personales en salidas o prompts.
- Centralizar reglas de privacidad, especialidades, urgencias y proveedores LLM en archivos YAML externos en `configuracion/`, siendo la única fuente de la verdad compartida entre baseline, LLM, validadores y capa de seguridad (`privacidad.yaml` nunca se envía al LLM).
- Unificar la integración con proveedores de IA (`gemini` activo por defecto, `openai`, `deepseek`, `ollama` y `simulado`) mediante protocolo OpenAI-compatible referenciando variables de entorno desde `.env`.
- Conservar el entregable desacoplado y ejecutable sin depender de agent-framework.

## Tecnologias decididas

- **Lenguaje y gestor:** Python `3.13.7` (`requires-python >= 3.11`) con `uv 0.13.1`, `pyproject.toml` y `uv.lock`.
- **Ejecución:** `pydantic==2.14.4`, `httpx==0.29.0`, `pyyaml==6.0.5`, `python-dotenv==1.2.4`.
- **Calidad y tipado:** `pytest==9.2.0` (`testpaths = ["pruebas"]`, `addopts = "-v"`), `ruff==0.17.7` y `mypy==2.5.0` (`strict = true`).

## Componentes implementados

### 1. Configuración externa en YAML (`configuracion/`)
- `configuracion/privacidad.yaml`: política de entrada (`longitud_minima_util: 15`, `bloquear_si_identificador_residual: true`), política de salida (`verificar_fila_antes_exportar: true`, `registrar_valores_originales: false`), 7 reglas ordenadas de reemplazo PII (correos, RUT con/sin etiqueta sin exigir Módulo 11, teléfonos chilenos y nombres tras `Paciente`/tratamiento) y 4 patrones independientes de auditoría residual.
- `configuracion/especialidades.yaml`: catálogo cerrado extensible de 6 especialidades (`Cardiología`, `Traumatología`, `Dermatología`, `Gastroenterología`, `Salud mental`, `Otra`), descripciones para inyección dinámica y señales/palabras clave del baseline.
- `configuracion/urgencias.yaml`: niveles (`Urgente`, `Preferente`, `Regular`, `Revisión humana`), `umbral_confianza_revision: 0.70`, `max_palabras_explicacion: 30`, `prefijo_respaldo: "[Respaldo]"`, marcadores de negación y señales críticas deterministas de seguridad.
- `configuracion/llm.yaml`: único punto de configuración del proveedor (`proveedor_activo: "gemini"`, `gemini-2.5-flash`) y perfiles `openai`, `deepseek`, `ollama` y `simulado` con tarifas por millón de tokens y nombres de variables de entorno (sin secretos literales).

### 2. Modelos y contratos (`src/derivaciones/modelos.py`)
- Define modelos Pydantic v2 inmutables (`ConfigDict(extra="forbid", frozen=True)`) para los 4 YAML y las estructuras del flujo (`DerivacionEntrada`, `ResultadoAnonimizacion`, `PropuestaClasificacion`, `RegistroSalidaCSV`).
- `RegistroSalidaCSV` garantiza exactamente las 5 columnas de `documentos UC/formato_salida.md` (`COLUMNAS_SALIDA_CSV`), límite de 30 palabras, `confianza` en `[0.0, 1.0]` y validación dinámica contra los catálogos YAML cargados (`validar_contra_configuracion`).
- Pruebas asociadas: `pruebas/test_modelos.py` (8 casos).

### 3. Validador de configuración (`src/derivaciones/validador_configuracion.py`)
- Expone `cargar_configuracion(directorio_configuracion: Path) -> ConfiguracionSistema` con verificación *fail-fast* al arrancar.
- Compila y valida expresiones regulares de `privacidad.yaml`, comprueba unicidad y coherencia de catálogos por defecto en `especialidades.yaml` y `urgencias.yaml`, verifica que `proveedor_activo` exista y rechaza posibles secretos literales en `variable_api_key` mediante `PATRON_VARIABLE_ENTORNO`.
- Pruebas asociadas: `pruebas/test_validador_configuracion.py` (9 casos).

### 4. Anonimizador PII y compuertas (`src/derivaciones/anonimizador.py`)
- Clase `AnonimizadorPrivacidad(configuracion: ConfiguracionPrivacidad)`:
  - `anonimizar(texto: str) -> ResultadoAnonimizacion`: oculta PII siguiendo el orden de reglas de `privacidad.yaml`, mide la longitud clínica útil descontando marcadores `[...]`, aplica `patrones_auditoria_residual` y bloquea el envío (`es_utilizable = False`) si queda texto insuficiente o algún identificador residual.
  - `detectar_identificadores_residuales(texto: str) -> tuple[str, ...]`: segunda barrera independiente de detección PII.
  - `verificar_fila_salida(registro: RegistroSalidaCSV) -> tuple[bool, tuple[str, ...]]`: control previo a la exportación CSV que verifica todas las columnas de texto contra patrones residuales y reglas activas.
- Pruebas asociadas: `pruebas/test_anonimizador.py` (9 casos, incluyendo auditoría de 0 fugas sobre las 120 filas de `documentos UC/derivaciones.csv`).

### 5. Puertas de validación (`contrato_validacion.json`)
- Contrato versión 2 sobre módulo único `.` (`derivaciones`) con 3 puertas bloqueantes:
  - `pruebas-derivaciones` (`unitarias`): `uv run pytest -v`
  - `lint-derivaciones` (`lint`): `uv run ruff check src pruebas`
  - `tipos-derivaciones` (`tipos`): `uv run mypy src pruebas`

## Regla de mantenimiento

Este documento describe solo componentes comprobados. Cada cambio de arquitectura debe actualizar contratos, rutas, ejecucion y pruebas relacionadas. Las puertas por modulo se declaran en `contrato_validacion.json`; los contratos verticales propios del dominio se registran como comandos de tipo `integracion`, `e2e`, `schema` o `contrato`.

La integridad estatica del repositorio se comprueba con `scripts/validar_integridad_proyecto.py`; las pruebas ejecutables se comprueban con `scripts/validar_cierre_tarea.py`.

El contrato de validación v2 declara capacidades y ámbito; añade tipos, seguridad, dependencias, compatibilidad, reproducibilidad y externas cuando correspondan. Mantiene lectura v1 con mínimos observados visibles; no permite retirar una puerta requerida para cerrar. La matriz de riesgos relaciona cada invariante con sus controles y pruebas. El registro de incidencias conserva causas comprobadas e hipótesis sin secretos. Las pruebas controladas y la evidencia externa mantienen resultados separados.

La versión 0.2.0-alpha.24 conserva el esquema v1/v2 y añade evidencia positiva de casos en las puertas de pruebas. Reconoce resúmenes de unittest, pytest y Node; registra casos ejecutados, fallidos y omitidos. Un ejecutor personalizado emite una sola línea `RESULTADO_PRUEBAS_JSON:{"version_resultado":1,"ejecutadas":5,"fallidas":0,"omitidas":0}` después de sus aserciones y limpieza. El contador corresponde a casos reales; el formato requiere control independiente del ejecutor y no autentica una afirmación. Cero casos ejecutados, todos omitidos, salida arbitraria o contadores contradictorios bloquean. Cada módulo ejecutable descubierto aparece en el contrato; un módulo Python, Flutter, firmware, Rust, Go o CMake omitido bloquea también la CI estática.
