# Plan de desarrollo — Proyecto Derivaciones

**Estado inicial:** Inicializando
**Fase activa:** Fase 0 — Setup

## Objetivo vigente

Componente del desafio tecnico individual AI Build Day de UC CHRISTUS (Problema 6: Derivaciones, clasificar y priorizar con IA). Lee derivaciones medicas ficticias en texto libre desde atencion primaria, oculta datos personales inventados antes de procesar, propone especialidad (lista cerrada de 6), urgencia (Urgente, Preferente, Regular o Revision humana), explicacion de hasta 30 palabras citando al menos un dato del texto y marca de confianza, sin clasificar nunca una derivacion Urgente como Regular, con respaldo automatico a regla simple y evaluacion reproducible contra 40 casos etiquetados. Usuarios: gestora de derivaciones, medico revisor, responsable de privacidad y jefatura.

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
- Comenzar la implementacion del componente de clasificacion antes de revisar los archivos oficiales (y el documento de contexto previo) y acordar estructura, tecnologias, arquitectura y plan de trabajo.

## Hito activo

- [ ] Revisar los archivos oficiales de UC CHRISTUS (y el documento de contexto previo si se incorpora), identificar restricciones y ambiguedades reales en los datos y presentar una propuesta de estructura, tecnologias, arquitectura y plan de trabajo para aprobacion antes de implementar el clasificador.

## Criterio de actualizacion

Solo se marca una tarea como completada después de que `scripts/validar_cierre_tarea.py . --solo-verificaciones` devuelva codigo cero. La puerta completa debe registrar después los comandos, directorios y codigos reales; una cobertura inferida o ausente se declara explícitamente.
La CI comprueba además memoria, contrato y actualizacion simultanea de estado, plan y registro mediante `scripts/validar_integridad_proyecto.py`.
