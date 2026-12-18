# Plan de desarrollo — Proyecto Derivaciones

**Estado actual:** MVP completado y cerrado (Pasos 1–8 y los 3 bonus verificados)
**Fase activa:** Entrega final completada

## Objetivo vigente

Componente del desafio tecnico individual de Talento UC CHRISTUS · Desarrollo de software con IA (Problema 6: Derivaciones, clasificar y priorizar con IA). Lee derivaciones medicas ficticias en texto libre desde atencion primaria, oculta datos personales inventados antes de procesar, propone especialidad (lista cerrada de 6), urgencia (Urgente, Preferente, Regular o Revision humana), explicacion de hasta 30 palabras citando al menos un dato del texto y marca de confianza, sin clasificar nunca una derivacion Urgente como Regular, con respaldo automatico a regla simple y evaluacion reproducible contra 40 casos etiquetados (generando salida completa para las 120 derivaciones). Usuarios: gestora de derivaciones, medico revisor, responsable de privacidad y jefatura.

## Alcance obligatorio

- Ocultar telefonos, correos, RUT y nombres inventados antes de procesar o enviar a un modelo externo, con cero fugas en salidas o prompts (R4, CA2).
- Emitir por cada derivacion especialidad (Cardiologia, Traumatologia, Dermatologia, Gastroenterologia, Salud mental u Otra), urgencia (Urgente, Preferente, Regular o Revision humana), explicacion de hasta 30 palabras citando al menos un dato del texto y marca de confianza (R1, R2, CA3).
- Garantizar cero derivaciones Urgentes clasificadas como Regular; los casos dudosos o con senales de alarma pasan a Revision humana (R3, CA1).
- Implementar una regla simple de palabras clave como linea base comparativa y respaldo automatico marcado cuando falle el servicio de IA (R5, R6, CA4).
- Ejecutar evaluacion reproducible sobre las 40 derivaciones etiquetadas, generar salida.csv conforme a formato_salida.md, justificar metrica vs. regla simple y explicar 3 errores (R5, CA5).
- Entregar codigo reproducible y README (decisiones, resultados, limites, resguardos de privacidad y costo estimado por derivacion) ejecutables independientemente de agent-framework.

## Alcance deseable

- Procesar las 80 derivaciones sin etiqueta como prueba adicional de robustez y validacion de formato.
- Incorporar pruebas automatizadas especificas para sintomas negados y urgentes sin palabras clave tipicas.

## Fuera del alcance inmediato

- Uso clinico real o toma de decisiones automatizada sin intervencion humana (datos 100 % ficticios; el componente solo propone, R7).
- Sobreingenieria: APIs web, frontend, bases de datos, RAG, fine-tuning, sistemas multiagente o dependencias no justificadas para un desafio de 4 a 6 horas.

## Tareas y avance comprobado

### Bloque Base — Configuración y Privacidad (Pasos 0 a 3)

- [x] Revisar los 5 archivos oficiales de UC CHRISTUS, incorporarlos en `documentos UC/`, identificar restricciones/ambigüedades reales y acordar arquitectura modular basada en YAML (`gemini` activo, salida para 120 filas, TDD ejecutado por el usuario).
- [x] **Paso 1:** Crear `pyproject.toml` (`uv`), `contrato_validacion.json`, `.env.ejemplo` y los 4 YAML fuente de verdad (`configuracion/privacidad.yaml`, `configuracion/especialidades.yaml`, `configuracion/urgencias.yaml`, `configuracion/llm.yaml`).
- [x] **Paso 2 (TDD):** Implementar `src/derivaciones/modelos.py` y `src/derivaciones/validador_configuracion.py` con `pruebas/test_modelos.py` y `pruebas/test_validador_configuracion.py`.
- [x] **Paso 3 (TDD):** Implementar `src/derivaciones/anonimizador.py` con `pruebas/test_anonimizador.py` (incluyendo auditoría sobre las 120 derivaciones reales de `documentos UC/derivaciones.csv`) y verificación visual directa sobre PII.

### Bloque Clasificación, Seguridad, Evaluación y Generalización (Pasos 4 a 7+)

- [x] **Paso 4 (TDD):** Implementar `src/derivaciones/clasificador_reglas.py` (baseline desde YAML + modo respaldo marcado) y `pruebas/test_clasificador_reglas.py`.
- [x] **Paso 5 (TDD):** Implementar `src/derivaciones/adaptador_llm.py` (OpenAI-compatible + modo simulado) y `src/derivaciones/clasificador_ia.py` (inyección dinámica desde YAML, cero PII, `SYSTEM_PROMPT_GENERICO` v2) con `pruebas/test_adaptador_llm.py` y `pruebas/test_clasificador_ia.py`.
- [x] **Paso 6 (TDD):** Implementar `src/derivaciones/validador_respuesta.py`, `src/derivaciones/capa_seguridad.py` y `src/derivaciones/orquestador.py` con `pruebas/test_validador_respuesta.py`, `pruebas/test_capa_seguridad.py` y `pruebas/test_orquestador.py`.
- [x] **Paso 7 (TDD):** Implementar `src/derivaciones/evaluador.py` y `src/derivaciones/cli.py` (con indicador de avance sin PII) junto a `pruebas/test_evaluador.py` y `pruebas/test_cli.py`, y ejecutar corridas reales comparativas (`gemini-3.1-flash-lite` y `gemini-4-hydrogen`).
- [x] **Iteración EDA y Generalización:** Analizar signos, síntomas (afirmados/negados) y exámenes de los 40 controles vs. las 80 derivaciones sin etiqueta; rediseñar `configuracion/especialidades.yaml` (`descripcion` clínica amplia + `examenes_asociados` + `reglas_red_asistencial`) y cubrir con pruebas nuevas (74 casos en verde).

### Entrega Final (Paso 8)

- [x] **Bonus 1, 2 y 3 + Confianza objetiva unificada:** implementar desglose automático de errores por tipo de derivación en `evaluador.py`, set reproducible `pruebas/casos_ambiguos_vacios.csv` con pruebas E2E (`test_casos_ambiguos_vacios.py`), ejecución local gratuita con Ollama (`qwen3:4b-instruct-2507-q4_K_M`) y modo `simulado`, y fórmula objetiva unificada de pertinencia clínica (3 dimensiones) con `auditoria_confianza` en `reporte_evaluacion.json`.
- [x] **Paso 8:** ejecutar pasadas finales comparativas (`deepseek`, `gemini-4-hydrogen`, `gemini-3.1-flash-lite`, `ollama`, `simulado` y respaldo total 126/126), actualizar tarifas oficiales en `llm.yaml`, auditar las 120 filas de `salidas/salida.csv`, redactar `README.md` entregable y ejecutar el cierre formal del MVP.

## Criterio de actualizacion

Solo se marca una tarea como completada después de que `scripts/validar_cierre_tarea.py . --solo-verificaciones` devuelva codigo cero. La puerta completa debe registrar después los comandos, directorios y codigos reales; una cobertura inferida o ausente se declara explícitamente.
La CI comprueba además memoria, contrato y actualizacion simultanea de estado, plan y registro mediante `scripts/validar_integridad_proyecto.py`.
