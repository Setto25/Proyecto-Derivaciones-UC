# Estado del proyecto Proyecto Derivaciones

**Última actualización:** 2026-12-18
**Zona horaria:** America/Santiago
**Estado general:** En desarrollo — Pipeline completo (Pasos 1–7) y mejora de generalización verificados
**Fase activa:** Fase 2 — Validación multi-modelo con nuevo `especialidades.yaml` y cierre final (Paso 8)

## 1. Objetivo vigente

Componente del desafio tecnico individual AI Build Day de UC CHRISTUS (Problema 6: Derivaciones, clasificar y priorizar con IA). Lee derivaciones medicas ficticias en texto libre desde atencion primaria, oculta datos personales inventados antes de procesar, propone especialidad (lista cerrada de 6), urgencia (Urgente, Preferente, Regular o Revision humana), explicacion de hasta 30 palabras citando al menos un dato del texto y marca de confianza, sin clasificar nunca una derivacion Urgente como Regular, con respaldo automatico a regla simple y evaluacion reproducible contra 40 casos etiquetados (y exportacion completa para las 120 derivaciones). Usuarios: gestora de derivaciones, medico revisor, responsable de privacidad y jefatura.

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
- Proveedor activo por defecto en `configuracion/llm.yaml`: `gemini` (`gemini-3.1-flash-lite`) mediante protocolo OpenAI-compatible, junto a perfiles `openai`, `deepseek`, `ollama` y `simulado` (credenciales en `.env` fuera de Git).

## 4. Decisiones vigentes

1. Tomar los 5 archivos de UC CHRISTUS en `documentos UC/` como fuente primaria de requerimientos y mantener `configuracion/urgencias.yaml` fiel a `guia_urgencia.md` (sin inflar diccionarios a medida).
2. Usar 4 archivos YAML externos (`privacidad.yaml`, `especialidades.yaml`, `urgencias.yaml`, `llm.yaml`) como única fuente de la verdad compartida para anonimización, línea base, LLM (inyectando dinámicamente catálogos sin fijarlos en `SYSTEM_PROMPT_GENERICO` y sin exponer `privacidad.yaml`), validación y capa de seguridad.
3. **EDA y generalización de `especialidades.yaml` (2026-12-18):** ante la ausencia de un diccionario oficial de signos/síntomas por especialidad en los insumos de UC, se realizó un EDA completo comparando los 40 casos etiquetados contra los 80 sin etiqueta (40 plantillas únicas en los 40; `63/80` copias exactas y `17/80` variaciones menores de tiempo/lateralidad; `0/80` cuadros inéditos). Para evitar sobreajuste y mejorar la generalización fuera del desafío, se rediseñó `especialidades.yaml` separando `descripcion` clínica general por sistema/órgano, `examenes_asociados` y `reglas_red_asistencial`, retirando reglas frágiles (`170/100`, `posoperatorio` genérico) y dejando síntomas ambiguos compartidos al razonamiento del LLM.
4. **Prompt v2 con defensa contra *prompt injection*:** `SYSTEM_PROMPT_GENERICO` trata `TEXTO_DERIVACION` exclusivamente como datos, evalúa urgencia jerárquicamente de mayor a menor prioridad, conserva negaciones en la cita literal y deriva a `Revisión humana` ante falta de evidencia o duda.
5. **Observabilidad CLI sin PII:** `orquestador.py` y `cli.py` reportan avance por derivación en consola (`[  1/120]`) sin imprimir textos clínicos ni identificadores personales (desactivable con `--sin-progreso`).
6. **Diferido para evolución futura:** calibración objetiva de confianza (compuesta o por auto-consistencia) y normalización semántica mediante embeddings/RAG clínico, documentados como mejoras futuras en `README.md`.

## 5. Artefactos de documentación

- `AGENTS.md`, `CLAUDE.md`, `.agents/skills/`, `.claude/skills/`.
- `documentacion/INDICE_LECTURA_AGENTES.md`, `PLAN_DESARROLLO.md`, `DOCUMENTACION_TECNICA.md`, `REGISTRO_CAMBIOS.md`, `GUIA_OPERACION.md`, `MATRIZ_RIESGOS.md`.
- `contrato_validacion.json`, `documentacion/EVIDENCIA_CIERRE.json`.
- `scripts/validar_integridad_proyecto.py`, `.github/workflows/validacion-proyecto.yml`.

## 6. Implementado hasta ahora

- **Pipeline completo (`src/derivaciones/`):**
  - `modelos.py`: contratos Pydantic estrictos e inmutables (incluyendo `examenes_asociados` y `reglas_red_asistencial` en `DefinicionEspecialidad`).
  - `validador_configuracion.py`: carga y validación *fail-fast* de los 4 YAML.
  - `anonimizador.py`: reemplazo PII configurable, compuerta de entrada (`longitud_minima_util` + `patrones_auditoria_residual`) y control de privacidad de salida (`verificar_fila_salida`).
  - `clasificador_reglas.py`: línea base por palabras clave desde YAML y modo respaldo `[Respaldo]`.
  - `adaptador_llm.py`: cliente único OpenAI-compatible (`/chat/completions` con reintentos) y `AdaptadorSimulado`.
  - `clasificador_ia.py`: `SYSTEM_PROMPT_GENERICO` v2, inyección dinámica desde YAML y barrera anti-PII saliente.
  - `validador_respuesta.py`: valida categorías YAML, límite de 30 palabras y cita textual significativa.
  - `capa_seguridad.py`: bloqueos deterministas (`Urgente -> Regular = 0`, respeto de negaciones por cláusula, umbral `0.70`, validación fallida).
  - `orquestador.py`: flujo integral de tu diagrama con `callback_progreso` opcional sin PII.
  - `evaluador.py` y `cli.py`: métricas (exactitud, macro-F1, recall exacto/seguro, `Urg->Reg`, tasa revisión), comparación contra baseline, costos USD y exportación de `salidas/salida.csv` (120 filas) + `reporte_evaluacion.json`.
- **Suite TDD (`pruebas/`):** 12 archivos con **74 casos** (`test_modelos.py`, `test_validador_configuracion.py`, `test_anonimizador.py`, `test_clasificador_reglas.py`, `test_adaptador_llm.py`, `test_clasificador_ia.py`, `test_validador_respuesta.py`, `test_capa_seguridad.py`, `test_orquestador.py`, `test_evaluador.py`, `test_cli.py`).
- **Verificación comprobada (en `D:\PROYECTOS\Challenge UC\Proyecto-Derivaciones`):**
  - `uv run pytest -v` → código `0` (**74 passed**, 0 failed, 0 skipped en `2.50s`).
  - `uv run ruff check src pruebas` → código `0` (`All checks passed!`).
  - `uv run mypy src pruebas` → código `0` (`Success: no issues found in 24 source files`).
  - `uv run python scripts/validar_cierre_tarea.py . --solo-verificaciones --salida-evidencia documentacion/EVIDENCIA_CIERRE.json` → código `0` (`Prevalidacion aprobada.`).
  - **Corridas externas documentadas:** `gemini-3.1-flash-lite` (v1 y v2: `100 %` especialidad y urgencia en 40, `0 Urg->Reg`, `0` fugas PII), `gemini-4-hydrogen` (estrés `93/120` fallbacks con `0 Urg->Reg`, pago v1 `97,5 %` urgencia y pago v2 `40/40` arquetipos consistentes en las 120 filas).

## 7. Tecnologías decididas

- Python `3.13.7` (`requires-python >= 3.11`) administrado con `uv 0.13.1`.
- Ejecución: `pydantic==2.14.4`, `httpx==0.29.0`, `pyyaml==6.0.5`, `python-dotenv==1.2.4`.
- Desarrollo y verificación: `pytest==9.2.0`, `ruff==0.17.7`, `mypy==2.5.0`, `types-pyyaml==6.0.12.20261216`.

## 8. Siguiente paso lógico

Re-ejecutar opcionalmente el CLI con Gemini (y/o DeepSeek) sobre el nuevo `configuracion/especialidades.yaml`, generar el `salidas/salida.csv` definitivo, redactar el `README.md` entregable (decisiones, análisis EDA, comparativa de modelos, 3+ errores explicados, resguardos de privacidad, costos y límites) y realizar el cierre final del MVP (Paso 8).

## 9. Protocolo obligatorio de actualización

Después de completar cada módulo se actualiza este archivo con: qué se implementó, tecnologías/versiones, ubicación, cómo se ejecuta/verifica, resultados reales con comando/directorio/código, cambios de decisión y siguiente paso lógico. El detalle histórico se agrega en `documentacion/REGISTRO_CAMBIOS.md`.

## 10. Bloqueos y datos pendientes

- Pendiente únicamente completar `DEEPSEEK_API_KEY` en `.env` si se desea incluir corrida real de DeepSeek antes del `README.md` final; sin bloqueos técnicos para el cierre del MVP.
