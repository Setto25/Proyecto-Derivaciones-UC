# Estado del proyecto Proyecto Derivaciones

**Última actualización:** 2026-12-18
**Zona horaria:** America/Santiago
**Estado general:** MVP completado y verificado — Entregable final (`README.md`, `salidas/salida.csv`, 80 pruebas y 3 bonus) cerrado
**Fase activa:** Entrega final completada (Pasos 1–8 cerrados)

## 1. Objetivo vigente

Componente del desafio tecnico individual de Talento UC CHRISTUS · Desarrollo de software con IA (Problema 6: Derivaciones, clasificar y priorizar con IA). Lee derivaciones medicas ficticias en texto libre desde atencion primaria, oculta datos personales inventados antes de procesar, propone especialidad (lista cerrada de 6), urgencia (Urgente, Preferente, Regular o Revision humana), explicacion de hasta 30 palabras citando al menos un dato del texto y marca de confianza, sin clasificar nunca una derivacion Urgente como Regular, con respaldo automatico a regla simple y evaluacion reproducible contra 40 casos etiquetados (y exportacion completa para las 120 derivaciones). Usuarios: gestora de derivaciones, medico revisor, responsable de privacidad y jefatura.

## 2. Alcance priorizado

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

## 3. Infraestructura confirmada

- Entorno local Windows con Python `3.13.7` y gestor de paquetes `uv 0.13.1` (`pyproject.toml` + `uv.lock`).
- Archivos oficiales de UC CHRISTUS en `documentos UC/` (`derivaciones.csv`, `etiquetas.csv`, `guia_urgencia.md`, `formato_salida.md`, `LEEME.txt`).
- Proveedor activo por defecto en `configuracion/llm.yaml`: `deepseek` (`deepseek-chat`) mediante protocolo OpenAI-compatible, junto a perfiles `gemini` (`gemini-4-hydrogen`, tarifa oficial `$0.75 / $3.75`), `openai`, `ollama` (`qwen3:4b-instruct-2507-q4_K_M`) y `simulado` (credenciales en `.env` fuera de Git).

## 4. Decisiones vigentes

1. Tomar los 5 archivos de UC CHRISTUS en `documentos UC/` como fuente primaria de requerimientos y mantener `configuracion/urgencias.yaml` fiel a `guia_urgencia.md` (sin inflar diccionarios a medida).
2. Usar 4 archivos YAML externos (`privacidad.yaml`, `especialidades.yaml`, `urgencias.yaml`, `llm.yaml`) como única fuente de la verdad compartida para anonimización, línea base, LLM (inyectando dinámicamente catálogos sin fijarlos en `SYSTEM_PROMPT_GENERICO` y sin exponer `privacidad.yaml`), validación y capa de seguridad.
3. **EDA y generalización de `especialidades.yaml` (2026-12-18):** ante la ausencia de un diccionario oficial de signos/síntomas por especialidad en los insumos de UC, se realizó un EDA completo comparando los 40 casos etiquetados contra los 80 sin etiqueta (40 plantillas únicas en los 40; `63/80` copias exactas y `17/80` variaciones menores de tiempo/lateralidad; `0/80` cuadros inéditos). Para evitar sobreajuste y mejorar la generalización fuera del desafío, se rediseñó `especialidades.yaml` separando `descripcion` clínica general por sistema/órgano, `examenes_asociados` y `reglas_red_asistencial`, retirando reglas frágiles (`170/100`, `posoperatorio` genérico) y dejando síntomas ambiguos compartidos al razonamiento del LLM.
4. **Prompt final (`SYSTEM_PROMPT`) con defensa contra *prompt injection* y descarte progresivo:** trata `TEXTO_DERIVACION` exclusivamente como datos, evalúa criterios y exclusiones jerárquicamente, distingue negación como descarte solo del nivel superior y evita saltar de *"sin señales de alarma"* directo a `Regular` sin evaluar síntomas progresivos o limitación funcional.
5. **Criterios de descarte (`exclusiones`) en `urgencias.yaml` y confianza objetiva unificada (3 dimensiones):** `ValidadorRespuesta.calcular_confianza_objetiva(...)` evalúa con la misma fórmula determinista (0.25 suficiencia clínica + 0.40 pertinencia de especialidad en YAML + 0.35 coherencia clínica de urgencia) tanto al LLM como al baseline/respaldo, registrando la nota en `salida.csv` y la razón detallada (`auditoria_confianza` + `motivos_revision`) en `salidas/reporte_evaluacion.json`.
6. **Observabilidad CLI sin PII y reportes de auditoría:** `orquestador.py` y `cli.py` reportan avance por derivación en consola (`[  1/120]`) sin imprimir textos clínicos ni identificadores personales (`--sin-progreso`), mientras `salidas/reporte_evaluacion.json` centraliza métricas, desglose de errores por tipo de derivación, auditoría de confianza y costos sin añadir columnas al CSV oficial.
7. **Diferido para evolución futura:** embeddings clínicos o calibración supervisada sobre corpus real autorizado y escalado a modelos locales de 7B–14B, documentados en la sección de límites de `README.md`.

## 5. Artefactos de documentación

- `AGENTS.md`, `CLAUDE.md`, `.agents/skills/`, `.claude/skills/`.
- `documentacion/INDICE_LECTURA_AGENTES.md`, `PLAN_DESARROLLO.md`, `DOCUMENTACION_TECNICA.md`, `REGISTRO_CAMBIOS.md`, `GUIA_OPERACION.md`, `MATRIZ_RIESGOS.md`.
- `contrato_validacion.json`, `documentacion/EVIDENCIA_CIERRE.json`.
- `scripts/validar_integridad_proyecto.py`, `.github/workflows/validacion-proyecto.yml`.

## 6. Implementado hasta ahora

- **Pipeline completo (`src/derivaciones/`):**
  - `modelos.py`: contratos Pydantic estrictos e inmutables (`examenes_asociados`, `reglas_red_asistencial`, `exclusiones`, `detalle_confianza` y soporte de textos vacíos delegados a compuerta).
  - `validador_configuracion.py`: carga y validación *fail-fast* de los 4 YAML.
  - `anonimizador.py`: reemplazo PII configurable, compuerta de entrada (`longitud_minima_util` + `patrones_auditoria_residual`) y control de privacidad de salida (`verificar_fila_salida`).
  - `clasificador_reglas.py`: línea base por palabras clave desde YAML y modo respaldo `[Respaldo]`.
  - `adaptador_llm.py`: cliente único OpenAI-compatible (`/chat/completions` con reintentos) y `AdaptadorSimulado`.
  - `clasificador_ia.py`: `SYSTEM_PROMPT` sin categorías fijas, inyección dinámica desde YAML (incluyendo exámenes, reglas de red y exclusiones) y barrera anti-PII saliente.
  - `validador_respuesta.py`: valida categorías YAML, límite de 30 palabras, cita textual significativa y calcula la confianza objetiva unificada (`calcular_confianza_objetiva`) con razón auditable.
  - `capa_seguridad.py`: bloqueos deterministas (`Urgente -> Regular = 0`, respeto de negaciones por cláusula, umbral `0.70` con motivo detallado, validación fallida).
  - `orquestador.py`: flujo integral con calificación objetiva unificada y `callback_progreso` opcional sin PII.
  - `evaluador.py` y `cli.py`: métricas, desglose automático de errores por tipo de derivación (`analisis_por_tipo_*`), `auditoria_confianza`, costos USD y exportación de `salidas/salida.csv` (120 filas, 5 columnas oficiales) junto a reportes duales `salidas/reporte_evaluacion.json` y `salidas/reporte_evaluacion.md` (legible para revisión humana).
- **Entregable y pruebas (`README.md`, `pruebas/`):**
  - `README.md`: entregable completo y desacoplado de `agent-framework` con decisiones, arquitectura, privacidad, instalación/ejecución reproducible (nube, Ollama local y simulado), resultados multi-modelo, análisis por tipo de derivación, 5 ejemplos reales de errores, prueba de textos ambiguos/vacíos, costos oficiales y límites honestos.
  - Suite TDD (`pruebas/`): 12 módulos de prueba con **83 casos** más conjunto reproducible `pruebas/casos_ambiguos_vacios.csv` y `pruebas/etiquetas_ambiguos_vacios.csv`.
- **Verificación comprobada (en `D:\PROYECTOS\Challenge UC\Proyecto-Derivaciones`):**
  - `uv run pytest -v` → código `0` (**83 passed**, 0 failed, 0 skipped en `2.927s`).
  - `uv run ruff check src pruebas` → código `0` (`All checks passed!`).
  - `uv run mypy src pruebas` → código `0` (`Success: no issues found in 25 source files`).
  - `uv run python scripts/validar_cierre_tarea.py . --solo-verificaciones --salida-evidencia documentacion/EVIDENCIA_CIERRE.json` → código `0` (`Prevalidacion aprobada.`).
  - **Corridas finales verificadas:** `deepseek/deepseek-chat` (`100 %` esp / `100 %` urg en 40, consistencia 3× en 120, `0 Urg->Reg`, `0` fugas PII, `US$ 0.000086`/deriv con caché), `gemini/gemini-4-hydrogen` (`100 %` / `100 %`, `0 Urg->Reg`, `US$ 0.001620`/deriv), `gemini/gemini-3.1-flash-lite` (`100 %` esp / `97,5 %` urg, 1 rev. humana por 31 palabras), `ollama/qwen3:4b-instruct-2507-q4_K_M` (`90 %` esp / `85 %` urg, `0 Urg->Reg`, `6/6` en ambiguos/vacíos, `US$ 0.00`), `simulado` (`100 %` esp / `75 %` urg, `0 Urg->Reg`, `US$ 0.00`), y caída total 126/126 (`Baseline + CapaSeguridad`, `0 Urg->Reg`).

## 7. Tecnologías decididas

- Python `3.13.7` (`requires-python >= 3.11`) administrado con `uv 0.13.1`.
- Ejecución: `pydantic==2.14.4`, `httpx==0.29.0`, `pyyaml==6.0.5`, `python-dotenv==1.2.4`.
- Desarrollo y verificación: `pytest==9.2.0`, `ruff==0.17.7`, `mypy==2.5.0`, `types-pyyaml==6.0.12.20261216`.

## 8. Siguiente paso lógico

MVP completo y cerrado. Listo para revisión final del repositorio y entrega del proceso Talento UC CHRISTUS · Desarrollo de software con IA (Problema 6).

## 9. Protocolo obligatorio de actualización

Después de completar cada módulo se actualiza este archivo con: qué se implementó, tecnologías/versiones, ubicación, cómo se ejecuta/verifica, resultados reales con comando/directorio/código, cambios de decisión y siguiente paso lógico. El detalle histórico se agrega en `documentacion/REGISTRO_CAMBIOS.md`.

## 10. Bloqueos y datos pendientes

- Sin bloqueos ni pendientes abiertos para el MVP.
