# Documentacion tecnica — Proyecto Derivaciones

## Objetivo del sistema

Componente del desafio tecnico individual AI Build Day de UC CHRISTUS (Problema 6: Derivaciones, clasificar y priorizar con IA). Lee derivaciones medicas ficticias en texto libre desde atencion primaria, oculta datos personales inventados antes de procesar, propone especialidad (lista cerrada de 6), urgencia (Urgente, Preferente, Regular o Revision humana), explicacion de hasta 30 palabras citando al menos un dato del texto y marca de confianza, sin clasificar nunca una derivacion Urgente como Regular, con respaldo automatico a regla simple y evaluacion reproducible contra 40 casos etiquetados. Usuarios: gestora de derivaciones, medico revisor, responsable de privacidad y jefatura.

## Arquitectura vigente

- Priorizar simplicidad, modularidad, separacion de responsabilidades, seguridad, mantenibilidad, reproducibilidad y evaluacion objetiva proporcionales a un desafio de 4 a 6 horas.
- Ejecutar ocultamiento de PII de forma obligatoria antes de cualquier clasificacion o llamada externa; prohibido filtrar datos personales en salidas o prompts.
- Mantener separados requerimientos oficiales, decisiones arquitectonicas, propuestas pendientes de evaluacion, instrucciones operativas para agentes y estado/progreso.
- Evitar sobreingenieria, documentacion redundante e incorporacion automatica de skills o dependencias innecesarias.
- Conservar el entregable desacoplado y ejecutable sin depender de agent-framework.

## Tecnologias decididas

- Por confirmar tras la revision inicial de archivos oficiales y restricciones (entregable como script o notebook reproducible).

## Componentes implementados

- Sin modulos implementados todavia.

## Regla de mantenimiento

Este documento describe solo componentes comprobados. Cada cambio de arquitectura debe actualizar contratos, rutas, ejecucion y pruebas relacionadas. Las puertas por modulo se declaran en `contrato_validacion.json`; los contratos verticales propios del dominio se registran como comandos de tipo `integracion`, `e2e`, `schema` o `contrato`.

La integridad estatica del repositorio se comprueba con `scripts/validar_integridad_proyecto.py`; las pruebas ejecutables se comprueban con `scripts/validar_cierre_tarea.py`.

El contrato de validación v2 declara capacidades y ámbito; añade tipos, seguridad, dependencias, compatibilidad, reproducibilidad y externas cuando correspondan. Mantiene lectura v1 con mínimos observados visibles; no permite retirar una puerta requerida para cerrar. La matriz de riesgos relaciona cada invariante con sus controles y pruebas. El registro de incidencias conserva causas comprobadas e hipótesis sin secretos. Las pruebas controladas y la evidencia externa mantienen resultados separados.

La versión 0.2.0-alpha.24 conserva el esquema v1/v2 y añade evidencia positiva de casos en las puertas de pruebas. Reconoce resúmenes de unittest, pytest y Node; registra casos ejecutados, fallidos y omitidos. Un ejecutor personalizado emite una sola línea `RESULTADO_PRUEBAS_JSON:{"version_resultado":1,"ejecutadas":5,"fallidas":0,"omitidas":0}` después de sus aserciones y limpieza. El contador corresponde a casos reales; el formato requiere control independiente del ejecutor y no autentica una afirmación. Cero casos ejecutados, todos omitidos, salida arbitraria o contadores contradictorios bloquean. Cada módulo ejecutable descubierto aparece en el contrato; un módulo Python, Flutter, firmware, Rust, Go o CMake omitido bloquea también la CI estática.
