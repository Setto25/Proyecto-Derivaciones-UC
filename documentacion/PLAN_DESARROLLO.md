# Plan de desarrollo — Proyecto Derivaciones

**Estado actual:** En desarrollo
**Fase activa:** Fase 1 — Bloque base cerrado; siguiente: Paso 4 (`clasificador_reglas.py`)

## Objetivo vigente

Componente del desafio tecnico individual AI Build Day de UC CHRISTUS (Problema 6: Derivaciones, clasificar y priorizar con IA). Lee derivaciones medicas ficticias en texto libre desde atencion primaria, oculta datos personales inventados antes de procesar, propone especialidad (lista cerrada de 6), urgencia (Urgente, Preferente, Regular o Revision humana), explicacion de hasta 30 palabras citando al menos un dato del texto y marca de confianza, sin clasificar nunca una derivacion Urgente como Regular, con respaldo automatico a regla simple y evaluacion reproducible contra 40 casos etiquetados (generando salida completa para las 120 derivaciones). Usuarios: gestora de derivaciones, medico revisor, responsable de privacidad y jefatura.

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
- [x] **Paso 2 (TDD):** Implementar `src/derivaciones/modelos.py` y `src/derivaciones/validador_configuracion.py` con `pruebas/test_modelos.py` (8 casos) y `pruebas/test_validador_configuracion.py` (9 casos).
- [x] **Paso 3 (TDD):** Implementar `src/derivaciones/anonimizador.py` con `pruebas/test_anonimizador.py` (9 casos, incluyendo auditoría sobre las 120 derivaciones reales de `documentos UC/derivaciones.csv`) y definir comando de inspección visual directa antes/después sobre las derivaciones con PII.

### Bloque Clasificación, Seguridad y Evaluación (Pasos 4 a 8)

- [ ] **Paso 4 (TDD):** Implementar `src/derivaciones/clasificador_reglas.py` (baseline desde YAML + modo respaldo marcado) y `pruebas/test_clasificador_reglas.py`.
- [ ] **Paso 5 (TDD):** Implementar `src/derivaciones/adaptador_llm.py` (OpenAI-compatible + modo simulado) y `src/derivaciones/clasificador_ia.py` (inyección dinámica desde YAML, cero PII) con sus pruebas.
- [ ] **Paso 6 (TDD):** Implementar `src/derivaciones/validador_respuesta.py`, `src/derivaciones/capa_seguridad.py` y `src/derivaciones/orquestador.py` (flujo completo del diagrama, cero `Urgente -> Regular`, desvío a `Revisión humana` con motivo).
- [ ] **Paso 7 (TDD):** Implementar `src/derivaciones/evaluador.py` y `src/derivaciones/cli.py`, generar `salidas/salida.csv` (120 filas) y reporte comparativo sobre las 40 etiquetadas + costos.
- [ ] **Paso 8:** Redactar `README.md` entregable (decisiones, resultados, 3 errores explicados, privacidad y costos) y ejecutar cierre final del MVP.

## Criterio de actualizacion

Solo se marca una tarea como completada después de que `scripts/validar_cierre_tarea.py . --solo-verificaciones` devuelva codigo cero. La puerta completa debe registrar después los comandos, directorios y codigos reales; una cobertura inferida o ausente se declara explícitamente.
La CI comprueba además memoria, contrato y actualizacion simultanea de estado, plan y registro mediante `scripts/validar_integridad_proyecto.py`.
