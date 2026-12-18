# Guia de operacion — Proyecto Derivaciones

## Estado operativo

MVP completado y verificado (Pasos 1–8 cerrados; `README.md`, `salidas/salida.csv`, `salidas/reporte_evaluacion.json` y 80 pruebas en verde).

## Infraestructura confirmada

- Entorno local Windows con Python `3.13.7` y `uv 0.13.1` (`pyproject.toml` + `uv.lock`).
- Proveedor de IA configurado en `configuracion/llm.yaml` con `deepseek` (`deepseek-chat`) activo por defecto vía protocolo OpenAI-compatible, junto a perfiles `gemini` (`gemini-4-hydrogen`), `openai`, `ollama` (`qwen3:4b-instruct-2507-q4_K_M`) y `simulado`; credenciales en `.env` fuera de Git.
- Archivos oficiales de UC CHRISTUS incorporados en `documentos UC/` (`derivaciones.csv`, `etiquetas.csv`, `guia_urgencia.md`, `formato_salida.md`, `LEEME.txt`) y set de casos borde en `pruebas/casos_ambiguos_vacios.csv`.

## Ejecucion local

1. Instalar o sincronizar dependencias del entorno reproducible:

```powershell
uv sync
```

2. Ejecutar el pipeline completo sobre las 120 derivaciones (con indicador de avance en vivo sin PII), generando `salidas/salida.csv`, `salidas/reporte_evaluacion.json` y `salidas/reporte_evaluacion.md`:

```powershell
# Proveedor activo en configuracion/llm.yaml (requiere API key en .env)
uv run python -m derivaciones.cli

# Modo offline simulado (sin API key ni conexión externa)
uv run python -m derivaciones.cli --proveedor simulado

# Proveedor alternativo guardando en rutas separadas para comparar resultados
uv run python -m derivaciones.cli --proveedor deepseek --salida-csv salidas/salida_deepseek.csv --reporte-json salidas/reporte_deepseek.json

# Modo silencioso sin indicador de avance por fila
uv run python -m derivaciones.cli --sin-progreso
```

3. Inspeccionar visualmente el antes y después de la anonimización sobre las 10 derivaciones con PII real de `documentos UC/derivaciones.csv` (sin guardar archivos ni enviar datos fuera):

```powershell
uv run python -c "import csv; from pathlib import Path; from derivaciones.validador_configuracion import cargar_configuracion; from derivaciones.anonimizador import AnonimizadorPrivacidad; a = AnonimizadorPrivacidad(cargar_configuracion(Path('configuracion')).privacidad); filas = list(csv.DictReader(open('documentos UC/derivaciones.csv', encoding='utf-8'))); [print(r['derivacion_id'], a.anonimizar(r['texto']).tipos_detectados, '\n  ANTES  :', r['texto'], '\n  DESPUES:', a.anonimizar(r['texto']).texto_anonimizado, '\n') for r in filas if a.anonimizar(r['texto']).tipos_detectados]"
```

## Verificacion

- Ejecutar la suite completa de pruebas automatizadas (83 casos):

```powershell
uv run pytest -v
```

- Ejecutar comprobacion de estilo y tipado estricto:

```powershell
uv run ruff check src pruebas
uv run mypy src pruebas
```

Se crea `contrato_validacion.json` desde `contrato_validacion.ejemplo.json` y se ajustan sus modulos, directorios, comandos, timeouts y documentos. La prevalidacion reproducible se ejecuta con:

```powershell
uv run python scripts/validar_cierre_tarea.py . --solo-verificaciones --salida-evidencia documentacion/EVIDENCIA_CIERRE.json
```

Solo un codigo cero habilita declarar el modulo terminado.

El contrato v2 declara `ambito` y las `capacidades` de cada módulo. La lectura de v1 conserva compatibilidad, pero una capacidad observada puede exigir puertas adicionales: se migra explícitamente a v2 y se agregan comandos reales; no se omite el control para recuperar una salida cero. `python scripts/diagnosticar_tarea.py . --solo-inspeccion --formato json` lista requisitos sin ejecutar verificaciones y devuelve 2; no acredita aprobación.

Antes de cuentas, panel, pagos o datos privados, completa `MATRIZ_RIESGOS.md` y vincula invariantes con las pruebas del contrato. Registra problemas y correcciones en `REGISTRO_INCIDENCIAS.md` sin secretos. Los controles de autorización viven en el servidor, también en cada Server Action.

La evidencia distingue local, integracion-controlada, sandbox-real y publicacion. El perfil de publicación agrega dependencias, compatibilidad, reproducción y pruebas externas. `python scripts/verificar_publicacion.py` comprueba artefactos vigentes con huella y responsable según las capacidades: HTTPS y, cuando correspondan, correo, webhook/pago sandbox y restauración. La integridad documental requiere revisión de la prueba real del proveedor; una simulación local no confirma entrega, webhook público ni publicación.

La comprobacion estatica independiente se ejecuta con `python scripts/validar_integridad_proyecto.py .`. En GitHub, `.github/workflows/validacion-proyecto.yml` la ejecuta en cada push y pull request con la revision base para exigir cambios simultaneos en estado, plan y registro. Esta puerta no instala dependencias ni reemplaza la prevalidacion ejecutable. Si falla `lint` o `build`, se repara el comando o la implementacion sin retirar la verificacion.

## Diagnostico

La incorporación de una Skill conserva las huellas anteriores de archivos personalizados. Una actualización con conflicto permanece bloqueada. La versión 0.2.0-alpha.24 respalda todos los archivos antes de escribir, revierte solo rutas intervenidas y conserva un respaldo de archivos y estado si falla la recuperación; el error identifica su directorio. Revisa ese respaldo y el estado real antes de intentar otra actualización. Un temporal preexistente se conserva y bloquea la transacción.

Una puerta de pruebas requiere un resumen reconocido con casos ejecutados. Si el ejecutor es personalizado, emite `RESULTADO_PRUEBAS_JSON` según DOCUMENTACION_TECNICA.md tras completar aserciones y limpieza; no reemplaza una prueba por impresiones o contadores ficticios. Si aparece `modulo-no-declarado`, incorpora ese módulo al contrato con sus comandos reales. La inspección no ejecuta ni aprueba puertas.

1. Reproduce el fallo con una entrada conocida.
2. Registra el error exacto y el componente afectado.
3. Aisla la capa responsable antes de cambiar codigo.
4. Verifica la correccion con la prueba que reproducia el fallo.
5. Ejecuta `python scripts/diagnosticar_tarea.py . --formato json` desde la raiz para incluir modulos anidados y revisar estados distintos de `APROBADO`.

## Bloqueos conocidos

- Sin bloqueos conocidos; el sistema opera con nube (DeepSeek/Gemini), LLM local gratuito (Ollama `qwen3:4b-instruct-2507-q4_K_M`) o modo offline determinista (`simulado`).

## Credenciales independientes del alojamiento

Mantiene `.env` privado en la raíz de ejecución y `.env.ejemplo` sin secretos en Git. El archivo usa valores literales; la configuración inyectada por el servidor prevalece. Los hashes bcrypt conservan `$` sin escapes; las comillas del archivo no se copian como parte del valor a un panel remoto. Una migración conserva cifrado, conexiones y hashes, verifica la lectura antes de retirar archivos heredados y bloquea conflictos. La generación inicial no cambia claves existentes; el panel o proveedor administra contraseñas persistidas. Un `.env` local no configura un alojamiento remoto ni se incorpora a la imagen pública.

Si el despliegue utiliza Cloud Run, referencia cada secreto por nombre/versión y concede acceso a la cuenta de servicio de la revisión. El archivo local no configura la nube. Mantiene variables normales para origen y modos; reserva Secret Manager para tokens, conexiones, cifrado y hash inicial. No declara publicación lista porque pase comprobaciones de formato; exige HTTPS, servicios y aceptación externa del consumidor.
