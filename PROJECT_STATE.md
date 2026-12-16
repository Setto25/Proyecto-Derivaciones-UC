# Estado del proyecto Proyecto Derivaciones

**Última actualización:** 2026-12-16
**Zona horaria:** America/Santiago
**Estado general:** Inicializando
**Fase activa:** Fase 0 — Setup

## 1. Objetivo vigente

Componente del desafio tecnico individual AI Build Day de UC CHRISTUS (Problema 6: Derivaciones, clasificar y priorizar con IA). Lee derivaciones medicas ficticias en texto libre desde atencion primaria, oculta datos personales inventados antes de procesar, propone especialidad (lista cerrada de 6), urgencia (Urgente, Preferente, Regular o Revision humana), explicacion de hasta 30 palabras citando al menos un dato del texto y marca de confianza, sin clasificar nunca una derivacion Urgente como Regular, con respaldo automatico a regla simple y evaluacion reproducible contra 40 casos etiquetados. Usuarios: gestora de derivaciones, medico revisor, responsable de privacidad y jefatura.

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
- Comenzar la implementacion del componente de clasificacion antes de revisar los archivos oficiales (y el documento de contexto previo) y acordar estructura, tecnologias, arquitectura y plan de trabajo.

## 3. Infraestructura confirmada

- Entorno local Windows proporcional a un desafio individual de 4 a 6 horas.
- Proveedor de IA pendiente de definir en la revision inicial (se acepta servicio externo con respaldo a regla simple, modelo local o simulado).
- Archivos oficiales de UC CHRISTUS disponibles en D:\PROYECTOS\Challenge UC\Datos (derivaciones.csv, etiquetas.csv, guia_urgencia.md, formato_salida.md, LEEME.txt).

## 4. Decisiones vigentes

1. Tomar el enunciado oficial y los 5 archivos entregados por UC CHRISTUS como fuente primaria de requerimientos; cualquier documento de contexto previo se trata como insumo preliminar no vinculante.
2. Mantener el producto entregable ejecutable y evaluable de forma independiente de agent-framework.
3. Diferenciar explicitamente requerimientos oficiales, decisiones arquitectonicas, propuestas pendientes de evaluacion, instrucciones operativas para agentes y estado del desarrollo.
4. Diferir la eleccion de stack/proveedor de IA y el inicio de la implementacion hasta revisar restricciones y ambiguedades de los datos oficiales y acordar la propuesta inicial.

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
- `contrato_validacion.json`: manifiesto opcional y versionado de modulos, comandos y puertas obligatorias; se crea desde `contrato_validacion.ejemplo.json`.
- `documentacion/EVIDENCIA_CIERRE.json`: ultima evidencia objetiva de cierre cuando se solicita su persistencia.
- `scripts/validar_integridad_proyecto.py`: puerta estatica para memoria, gestor, contrato y documentos del cambio.
- `.github/workflows/validacion-proyecto.yml`: ejecuta la puerta estatica en push y pull request cuando el proyecto usa GitHub.

## 6. Implementado hasta ahora

- Sin modulos implementados todavia.

## 7. Tecnologías decididas

- Por confirmar tras la revision inicial de archivos oficiales y restricciones (entregable como script o notebook reproducible).

## 8. Siguiente paso lógico

Revisar los archivos oficiales de UC CHRISTUS (y el documento de contexto previo si se incorpora), identificar restricciones y ambiguedades reales en los datos y presentar una propuesta de estructura, tecnologias, arquitectura y plan de trabajo para aprobacion antes de implementar el clasificador.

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

- Sin bloqueos conocidos.
