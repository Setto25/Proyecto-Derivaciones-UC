# Estado del proyecto Proyecto Derivaciones

**Última actualización:** 2026-12-16
**Zona horaria:** America/Santiago
**Estado general:** En desarrollo
**Fase activa:** Fase 1 — Bloque base de configuración y privacidad cerrado

## 1. Objetivo vigente

Componente del desafio tecnico individual AI Build Day de UC CHRISTUS (Problema 6: Derivaciones, clasificar y priorizar con IA). Lee derivaciones medicas ficticias en texto libre desde atencion primaria, oculta datos personales inventados antes de procesar, propone especialidad (lista cerrada de 6), urgencia (Urgente, Preferente, Regular o Revision humana), explicacion de hasta 30 palabras citando al menos un dato del texto y marca de confianza, sin clasificar nunca una derivacion Urgente como Regular, con respaldo automatico a regla simple y evaluacion reproducible contra 40 casos etiquetados (y salida completa para las 120 derivaciones). Usuarios: gestora de derivaciones, medico revisor, responsable de privacidad y jefatura.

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

- Entorno local Windows con Python 3.13.7 y gestor de paquetes `uv` 0.13.1 (`pyproject.toml` + `uv.lock`).
- Archivos oficiales de UC CHRISTUS incorporados en `documentos UC/` (`derivaciones.csv`, `etiquetas.csv`, `guia_urgencia.md`, `formato_salida.md`, `LEEME.txt`).
- Proveedor de IA activo por defecto en `configuracion/llm.yaml`: `gemini` (`gemini-2.5-flash`) mediante protocolo OpenAI-compatible, junto a perfiles `openai`, `deepseek`, `ollama` y `simulado` (credenciales referenciadas por nombre de variable de `.env`).

## 4. Decisiones vigentes

1. Tomar el enunciado oficial y los 5 archivos entregados por UC CHRISTUS en `documentos UC/` como fuente primaria de requerimientos.
2. Mantener el producto entregable ejecutable y evaluable de forma independiente de agent-framework.
3. Usar 4 archivos YAML externos (`configuracion/privacidad.yaml`, `configuracion/especialidades.yaml`, `configuracion/urgencias.yaml`, `configuracion/llm.yaml`) como única fuente de la verdad compartida para anonimización, línea base, LLM (inyectando catálogos dinámicamente sin fijarlos en el `system_prompt` y sin exponer `privacidad.yaml`), validación y capa de seguridad.
4. Centralizar el adaptador de IA en un único protocolo OpenAI-compatible con `gemini` activo por defecto y respaldo automático marcado hacia reglas simples; `llm.yaml` solo referencia nombres de variable de entorno, nunca secretos literales.
5. Exportar `salidas/salida.csv` para las **120 derivaciones** y ejecutar la evaluación comparativa contra `documentos UC/etiquetas.csv` (40 casos).
6. Seguir TDD paso a paso con paradas explícitas Rojo/Verde ejecutadas manualmente por el usuario, complementado con **evaluación visual directa del antes y después de la anonimización sobre las 10 derivaciones con PII real de `documentos UC/derivaciones.csv`**, y mantener docstrings y comentarios inline (`# ...`) en español y en tercera persona del singular.
7. Cambiar `addopts` de `-q` a `-v` en `pyproject.toml` y `contrato_validacion.json` para que `pytest` emita el resumen estándar requerido por `scripts/validar_cierre_tarea.py`.

## 5. Artefactos de documentación

- `AGENTS.md`: reglas permanentes reconocibles por los agentes de desarrollo.
- `CLAUDE.md`: puente de Claude Code hacia las reglas y el estado canonicos.
- `.agents/skills/`: Skills reutilizables y locales del repositorio.
- `.claude/skills/`: wrappers generados para descubrir las mismas Skills en Claude Code.
- `documentacion/INDICE_LECTURA_AGENTES.md`: puerta de entrada a la documentación.
- `documentacion/PLAN_DESARROLLO.md`: hitos, tareas, prioridades y criterios de aceptación.
- `documentacion/DOCUMENTACION_TECNICA.md`: arquitectura, flujos, ubicación y contratos.
- `documentacion/REGISTRO_CAMBIOS.md`: historial cronológico inmutable.
- `documentacion/GUIA_OPERACION.md`: referencia integral de operación y diagnóstico.
- `documentacion/MATRIZ_RIESGOS.md`: matriz de riesgos, invariantes y pruebas por capacidad.
- `contrato_validacion.json`: manifiesto versionado de módulos, comandos y puertas obligatorias.
- `documentacion/EVIDENCIA_CIERRE.json`: última evidencia objetiva de cierre generada por `validar_cierre_tarea.py`.
- `scripts/validar_integridad_proyecto.py`: puerta estatica para memoria, gestor, contrato y documentos del cambio.
- `.github/workflows/validacion-proyecto.yml`: ejecuta la puerta estatica en push y pull request cuando el proyecto usa GitHub.

## 6. Implementado hasta ahora

- **Ingesta oficial (`documentos UC/`):** 5 archivos oficiales incorporados y verificados en UTF-8 (`derivaciones.csv` con 120 filas, `etiquetas.csv` con 40 filas y 10 casos con PII dentro de las etiquetadas).
- **Configuración externa (`configuracion/`):** `privacidad.yaml` (7 reglas + 4 patrones de auditoría residual), `especialidades.yaml` (6 categorías oficiales), `urgencias.yaml` (4 niveles, umbral `0.70`, límite 30 palabras, señales críticas de seguridad) y `llm.yaml` (`gemini` activo).
- **Modelos y contratos (`src/derivaciones/modelos.py`):** modelos Pydantic estrictos e inmutables para configuración, derivaciones, anonimización, propuestas y `RegistroSalidaCSV` con validación dinámica contra YAML.
- **Validador *fail-fast* (`src/derivaciones/validador_configuracion.py`):** carga y valida los 4 YAML antes de iniciar el pipeline, rechazando regex inválidas, categorías incoherentes y posibles secretos literales en `llm.yaml`.
- **Anonimizador y compuertas de privacidad (`src/derivaciones/anonimizador.py`):** `AnonimizadorPrivacidad` con reemplazo PII configurable, compuerta de entrada (`longitud_minima_util` + `patrones_auditoria_residual`) y `verificar_fila_salida` previo a exportar CSV.
- **Suite TDD (`pruebas/`):**
  - `pruebas/test_modelos.py` (8 casos: contratos de entrada, propuestas, salida CSV ≤ 30 palabras, confianza `[0, 1]` y catálogo extensible).
  - `pruebas/test_validador_configuracion.py` (9 casos: carga real, regex rota, defaults inválidos, proveedor inexistente, secretos literales en YAML y archivo faltante).
  - `pruebas/test_anonimizador.py` (9 casos: PII chileno, preservación de cifras clínicas, extensibilidad YAML, compuertas por longitud/residual, auditoría cero fugas en las 120 filas reales y control de privacidad de salida).
- **Verificación comprobada (en `D:\PROYECTOS\Challenge UC\Proyecto-Derivaciones`):**
  - `uv run pytest -v` → código `0` (**26 passed**, 0 failed, 0 skipped).
  - `uv run ruff check src pruebas` → código `0` (`All checks passed!`).
  - `uv run mypy src pruebas` → código `0` (`Success: no issues found in 8 source files`).
  - `uv run python scripts/validar_cierre_tarea.py . --solo-verificaciones --salida-evidencia documentacion/EVIDENCIA_CIERRE.json` → código `0` (`Prevalidacion aprobada.`).

## 7. Tecnologías decididas

- Python `3.13.7` (`requires-python >= 3.11`) administrado con `uv 0.13.1`.
- Dependencias de ejecución: `pydantic==2.14.4`, `httpx==0.29.0`, `pyyaml==6.0.5`, `python-dotenv==1.2.4`.
- Dependencias de desarrollo y verificación: `pytest==9.2.0`, `ruff==0.17.7`, `mypy==2.5.0`, `types-pyyaml==6.0.12.20261216`.

## 8. Siguiente paso lógico

Avanzar al **Paso 4 (TDD `clasificador_reglas.py`)**: explicar e implementar en Parada Rojo las pruebas de `pruebas/test_clasificador_reglas.py` (clasificador baseline desde `especialidades.yaml`/`urgencias.yaml` y modo respaldo marcado `[Respaldo]`) para que el usuario las ejecute antes de escribir el código de producción.

## 9. Protocolo obligatorio de actualización

Después de completar cada módulo se actualiza este archivo con:

1. qué se implementó;
2. qué tecnologías y versiones se utilizaron;
3. dónde quedó cada componente;
4. cómo se ejecuta y cómo se verifica;
5. qué verificaciones pasaron, fallaron, no se ejecutaron o no estuvieron disponibles, con comando, directorio y codigo;
6. qué decisión cambió y por qué;
7. cuál es el siguiente paso lógico.

El detalle histórico se agrega, sin reescribir entradas anteriores, en `documentacion/REGISTRO_CAMBIOS.md`.

## 10. Bloqueos y datos pendientes

- Pendiente completar API key real (`GEMINI_API_KEY` en `.env`) cuando se ejecuten pruebas contra el proveedor externo en pasos posteriores; sin bloqueo para los módulos locales ni para el modo simulado/respaldo.
