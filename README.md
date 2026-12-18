# Proyecto Derivaciones — Clasificación y Priorización Segura de Derivaciones Médicas con IA

Para el actual proyecto se desarrolla un componente reproducible en Python orientado a apoyar la clasificación de **especialidad** y la priorización de **urgencia** de derivaciones médicas ficticias emitidas desde atención primaria. El sistema incorpora ocultamiento obligatorio de datos personales (PII) antes de cualquier procesamiento, configuración externa en archivos YAML como única fuente de verdad, una capa determinista de seguridad clínica, respaldo automático marcado ante fallos del servicio de inteligencia artificial y evaluación comparativa reproducible frente a una línea base de palabras clave.

---

## 1. Alcance, propósito y cumplimiento de R7 (rol humano en la decisión)

Algo que no busca este proyecto es sustituir el criterio clínico ni automatizar la asignación definitiva de horas o prioridades asistenciales sin supervisión profesional. Todos los registros utilizados corresponden a datos 100 % ficticios provistos en el contexto del proceso **Talento UC CHRISTUS · Desarrollo de software con IA** (Problema 6), y el criterio de urgencia empleado constituye una regla de ejemplo del ejercicio, no una norma clínica vigente.

En cumplimiento estricto de **R7** (*«El componente propone; la decisión final siempre la toma una persona»*), la arquitectura materializa la supervisión humana mediante cuatro mecanismos concretos:
- **Propuesta auditable y acotada:** cada derivación genera una propuesta de especialidad y urgencia acompañada de una explicación breve (≤ 30 palabras) que cita evidencia literal del texto original, de modo que el profesional revisor pueda contrastar rápidamente el fundamento sin depender de una caja negra.
- **Desvío seguro ante incertidumbre (`Revisión humana`):** en la eventualidad de que el texto carezca de evidencia clínica suficiente, presente contradicción con una señal crítica de riesgo o registre una confianza objetiva inferior al umbral configurado (`0.70`), el sistema no fuerza una clasificación definitiva y deriva el caso explícitamente a `Revisión humana`.
- **Calificación objetiva con trazabilidad:** la confianza entregada responde a criterios verificables de pertinencia clínica y su desglose queda registrado en informes legibles para auditoría.
- **Separación de resultados operativos y de auditoría:** el archivo de salida oficial conserva estrictamente las columnas solicitadas por el flujo de derivación, mientras los reportes complementarios permiten a gestores y profesionales clínicos inspeccionar errores, bloqueos y motivos de desvío.

---

## 2. Arquitectura modular y decisiones de diseño

### 2.1 Diseño modular y separación de responsabilidades

Se optó por una **arquitectura modular** con responsabilidades estrictamente separadas entre configuración, privacidad, clasificación por inteligencia artificial, clasificación por reglas, validación y calificación objetiva, seguridad clínica y evaluación. Esta decisión responde a razones prácticas concretas:
- Permite verificar cada etapa de manera aislada mediante desarrollo guiado por pruebas (TDD), identificando con precisión en qué componente se origina una falla (por ejemplo, una fuga de privacidad, un error de formato del modelo o un problema de criterio clínico).
- Facilita el reemplazo o la ampliación de proveedores de lenguaje, especialidades, criterios de urgencia o reglas de anonimización sin intervenir la lógica central del flujo.
- Permite reutilizar exactamente el mismo clasificador determinista de palabras clave tanto como **línea base comparativa** (evaluada de forma aislada) como en calidad de **respaldo automático** ante indisponibilidad del modelo externo, manteniendo intactos los controles de seguridad en operación.

### 2.2 Flujo del sistema

```mermaid
flowchart TD
    A["derivaciones.csv + 4 archivos YAML"] --> B["ValidadorConfiguracion (carga fail-fast)"]
    B --> C["AnonimizadorPrivacidad (ocultamiento PII)"]
    C --> D{"¿Texto útil y sin PII residual?"}
    D -- "No: vacío, solo PII, longitud útil insuficiente o PII residual" --> R1["Revisión humana (compuerta_privacidad, conf. 0.00)"]
    D -- "Sí" --> E["ClasificadorIA (vía AdaptadorLLM agnóstico)"]
    E -- "Fallo API, timeout o JSON inválido" --> F["ClasificadorReglas (Baseline / Respaldo [Respaldo])"]
    E --> G["ValidadorRespuesta (catálogos, ≤30 palabras, cita)"]
    F --> G
    G --> H["Cálculo unificado de confianza objetiva (3 dimensiones)"]
    H --> I{"CapaSeguridad: ¿propuesta segura y conf. ≥ 0.70?"}
    I -- "No: falla validación, señal crítica en Regular o texto ambiguo/sin evidencia (conf. < 0.70)" --> R2["Revisión humana (capa_seguridad)"]
    I -- "Sí" --> J["Control de privacidad de salida"]
    R1 --> J
    R2 --> J
    J --> K["salidas/salida.csv (5 columnas oficiales)"]
    J --> L["salidas/reporte_evaluacion.json y reporte_evaluacion.md"]
    C -. "Evaluación comparativa aislada (sin CapaSeguridad)" .-> F2["ClasificadorReglas (Baseline puro)"]
    F2 --> L
```

### 2.3 Resumen de decisiones técnicas y su justificación

| Decisión de diseño | Justificación práctica y clínica |
|---|---|
| **Configuración externa en 4 archivos YAML (`configuracion/`)** | Centraliza reglas de privacidad (`privacidad.yaml`), especialidades (`especialidades.yaml`), niveles de urgencia (`urgencias.yaml`) y perfiles de modelos (`llm.yaml`) como única fuente de verdad compartida entre IA, baseline, validadores y seguridad. Se evita fijar categorías o reglas en el `SYSTEM_PROMPT` y se impide el envío de `privacidad.yaml` a servicios externos. |
| **Interfaz `AdaptadorLLM` agnóstica al proveedor** | Desacopla `ClasificadorIA` de cualquier proveedor específico. El comportamiento se gobierna desde `configuracion/llm.yaml` mediante una interfaz común (`completar_json`). Actualmente se cuenta con un adaptador HTTP compatible con el estándar `/chat/completions` (utilizado por DeepSeek, Gemini, OpenAI y Ollama) y un adaptador simulado local; incorporar otros proveedores —como Anthropic o motores locales alternativos— requiere solo registrar su perfil en `llm.yaml` (y su adaptador si utiliza un esquema HTTP distinto) sin alterar la lógica clínica ni la capa de seguridad. |
| **Rediseño de `especialidades.yaml` a partir de EDA** | Al no disponerse de un diccionario oficial de signos y síntomas por especialidad en los insumos iniciales, se realizó un análisis exploratorio (EDA) entre los 40 casos etiquetados y los 80 sin etiqueta. Se comprobó que los 40 casos corresponden a 40 arquetipos únicos repetidos dos veces en las 80 derivaciones con ruido administrativo. Con el fin de evitar sobreajuste y mejorar la generalización, se separó `descripcion` clínica por sistema, `examenes_asociados` y `reglas_red_asistencial` explícitas. |
| **Criterios de descarte (`exclusiones`) en `urgencias.yaml` y refinamiento de `SYSTEM_PROMPT`** | En triaje real, los niveles no solo se delimitan por inclusión, sino que también por criterios de exclusión. Se incorporaron exclusiones generales en `Regular` (no incluir dolor persistente con irradiación, compromiso neurológico o deterioro funcional, ni bajar un cuadro activo únicamente por presentar un síntoma negado) y se explicitó en `SYSTEM_PROMPT` que descartar señales de alarma urgentes no implica caer al nivel más bajo sin evaluar progresión clínica. |
| **Fórmula objetiva unificada de confianza (3 dimensiones)** | Se descartó utilizar la autocalificación subjetiva del LLM y las constantes fijas del baseline, ya que impedían comparar ambos motores bajo un mismo criterio y fallaban en detectar textos administrativos o ambiguos cuando un modelo pequeño sobreestimaba su seguridad. Se implementó una única función determinista en `ValidadorRespuesta` orientada estrictamente a pertinencia clínica (ver sección 2.4). |
| **Salida oficial de 5 columnas + reportes duales (`.json` y `.md`)** | Para respetar estrictamente R1 y `formato_salida.md`, `salidas/salida.csv` contiene exclusivamente las 5 columnas oficiales (`derivacion_id,especialidad,urgencia,explicacion,confianza`). Como capacidad adicional del proyecto orientada a auditoría clínica y depuración, cada ejecución genera simultáneamente `salidas/reporte_evaluacion.json` (legible por máquina) y `salidas/reporte_evaluacion.md` (tablas legibles para revisión humana directa). |

### 2.4 Fórmula objetiva unificada de pertinencia clínica (`confianza`)

La nota de confianza (`0.00` a `1.00`) se calcula mediante el mismo algoritmo determinista para propuestas provenientes de modelos de lenguaje y del clasificador baseline/respaldo, evaluando exclusivamente tres dimensiones de pertinencia clínica del caso (sin mezclar reglas de formato del desafío, las cuales se validan aparte como compuerta binaria en `ValidadorRespuesta`):

| Dimensión clínica evaluada | Peso | Regla de puntuación | Ejemplo de cumplimiento | Ejemplo de incumplimiento |
|---|---:|---|---|---|
| **1. Suficiencia de evidencia clínica** | `0.25` | Tras excluir marcadores PII y vocabulario administrativo estándar, se contabilizan los términos clínicos significativos del texto: `≥ 3` → `0.25`; `1–2` → `0.15`; `0` → `0.00`. | `DER-027` (*deposiciones negras, mareos, hemoglobina baja*) → `0.25`; `DER-047` (*acné leve*) → `0.15` (sin penalizar casos breves legítimos). | `AMB-004` (solo texto administrativo sobre coordinación de hora) → `0.00`. |
| **2. Pertinencia objetiva de especialidad** | `0.40` | Verifica respaldo observable en `especialidades.yaml` para la especialidad propuesta: señal explícita (`derivar a ...`, certificado deportivo) → `0.40`; síntoma, hallazgo o examen asociado → `0.35`; sin respaldo en catálogo → `0.00`. | `DER-114` (*derivar a oftalmología* → `Otra`) → `0.40`; `DER-096` (*dolor lumbar* → `Traumatología`) → `0.35`. | `AMB-005` (*malestar general inespecífico* → `Otra` sin destino ni síntoma de catálogo) → `0.00`. |
| **3. Coherencia clínica de urgencia** | `0.35` | Comprueba ausencia de conflicto con señales críticas no negadas de `urgencias.yaml`: urgencia definida sin conflicto → `0.35`; incertidumbre declarada (`Revisión humana`) → `0.10`; propuesta `Regular` existiendo señal crítica no negada → `0.00`. | `DER-057` (*sin dolor de pecho ni falta de aire* → `Regular`) → `0.35`; `DER-006` (*vómitos con sangre* → `Urgente`) → `0.35`. | Propuesta `Regular` en `DER-027` existiendo *deposiciones negras + hemoglobina baja* → `0.00` (y bloqueo por `CapaSeguridad`). |

*(Cuando la compuerta de privacidad de entrada o salida bloquea la fila, la confianza se asigna en `0.00`.)* La cita de al menos un dato del texto se verifica como compuerta obligatoria independiente en `ValidadorRespuesta`, evitando penalizar injustamente derivaciones breves con un único hallazgo clínico. La razón detallada de cada puntaje se almacena en `auditoria_confianza` y `motivos_revision` dentro de `reporte_evaluacion.json` y `reporte_evaluacion.md`.

---

## 3. Resguardos de privacidad y seguridad (R4, CA2)

Un aspecto importante a considerar en el tratamiento de textos clínicos es que la exposición de identificadores personales puede ocurrir tanto en el texto enviado hacia un proveedor externo como en la salida generada por el modelo. Esto debido a que, aun ocultando datos en entrada, un modelo podría reproducir fragmentos residuales o generar formatos sensibles. Por esta razón el componente implementa una protección en capas:

1. **Anonimización obligatoria previa (`AnonimizadorPrivacidad`):** antes de clasificar o construir cualquier solicitud, se ejecutan 7 reglas ordenadas desde `configuracion/privacidad.yaml` que reemplazan correos electrónicos (`[CORREO]`), RUT chilenos (`[RUT]`), teléfonos chilenos (`[TELEFONO]`) y nombres precedidos por etiquetas o tratamientos (`[NOMBRE]`). Es importante mencionar que el patrón de RUT valida la estructura sintáctica sin exigir dígito verificador Módulo 11, sobre todo considerando que los datos ficticios del desafío contienen RUT con dígitos verificadores deliberadamente inválidos.
2. **Compuerta de entrada con auditoría residual:** si tras anonimizar persiste algún patrón sospechoso (`patrones_auditoria_residual`) o el contenido clínico remanente queda bajo `longitud_minima_util` (`15` caracteres útiles), el flujo bloquea la llamada al clasificador y envía la derivación directamente a `Revisión humana` (`confianza = 0.00`).
3. **Barrera saliente en `ClasificadorIA`:** previo a invocar el adaptador del modelo, se verifica nuevamente que el texto anonimizado carezca de identificadores residuales; ante cualquier hallazgo se lanza `ErrorPrivacidadSaliente`.
4. **Control de privacidad de salida (CSV e informes de auditoría):** antes de escribir cada fila en `salida.csv`, `verificar_fila_salida(...)` comprueba nuevamente que ningún campo filtre correos, RUT o teléfonos; adicionalmente, los mensajes de validación evitan hacer eco de valores crudos rechazados del LLM y `evaluador.py` sanitiza tanto `motivos_revision` como `auditoria_confianza` antes de emitir `reporte_evaluacion.json` y `reporte_evaluacion.md`. Si bien el texto ya atravesó el filtro de anonimización inicial, este control opera como segunda barrera de defensa en profundidad frente a tres escenarios: la eventualidad de que un identificador con formato anómalo escape a la redacción previa, que un modelo de lenguaje alucine o introduzca un dato con estructura de correo, RUT o teléfono al redactar la explicación o un campo inválido, o que una futura modificación en `privacidad.yaml` introduzca una omisión involuntaria. Si se detecta cualquier coincidencia en el CSV, la fila se bloquea y se reemplaza por un registro seguro en `Revisión humana` (`confianza = 0.00`).
5. **Defensa contra *prompt injection* en dos niveles:** `SYSTEM_PROMPT` instruye tratar el bloque `TEXTO_DERIVACION` exclusivamente como datos clínicos e ignorar cualquier orden embebida; adicionalmente, en la eventualidad de que un modelo obedezca una inyección e intente bajar una derivación crítica a `Regular`, `CapaSeguridad` intercepta las señales críticas no negadas y promueve la fila a `Revisión humana`.
6. **Gestión de credenciales:** las claves de API residen únicamente en `.env` (excluido del control de versiones); `ValidadorConfiguracion` rechaza valores que aparenten ser secretos literales dentro de `configuracion/llm.yaml`.

**Resultado comprobado:** **0 fugas de PII** en las 120 derivaciones oficiales (con detección exacta en los 10 registros con PII inyectada e inspección visual directa del antes y después de la anonimización) y **0 fugas** en los 6 casos borde.

---

## 4. Instalación y ejecución reproducible

### Requisitos
- Python 3.13 o superior y gestor de paquetes [`uv`](https://docs.astral.sh/uv/).

### Instalación y verificación técnica

```powershell
uv sync
uv run pytest -v
uv run ruff check src pruebas
uv run mypy src pruebas
```

La suite automatizada ejecuta **83 pruebas** sin requerir conexión a internet ni credenciales externas.

### Modos de ejecución del componente

1. **Ejecución con proveedor en nube (DeepSeek o Gemini):** se debe copiar `.env.ejemplo` a `.env`, definir la variable correspondiente (`DEEPSEEK_API_KEY` o `GEMINI_API_KEY`) y ejecutar:

```powershell
uv run python -m derivaciones.cli
```

Para seleccionar un proveedor específico de `configuracion/llm.yaml` en una corrida puntual sin modificar la configuración base, se utiliza el parámetro `--proveedor`:

```powershell
uv run python -m derivaciones.cli --proveedor gemini --salida-csv salidas/salida_gemini.csv --reporte-json salidas/reporte_gemini.json
```

2. **Ejecución sin servicios pagados — Modelo de lenguaje local gratuito (Ollama):** con [Ollama](https://ollama.com/) activo localmente y el modelo descargado (`ollama pull qwen3:4b-instruct-2507-q4_K_M`), se ejecuta:

```powershell
uv run python -m derivaciones.cli --proveedor ollama --salida-csv salidas/salida_ollama.csv --reporte-json salidas/reporte_ollama.json
```

3. **Ejecución sin servicios pagados — Modo determinista sin conexión (cero dependencias externas):**

```powershell
uv run python -m derivaciones.cli --proveedor simulado --salida-csv salidas/salida_simulado.csv --reporte-json salidas/reporte_simulado.json
```

4. **Ejecución sobre el conjunto reproducible de textos ambiguos, vacíos, solo-PII y *prompt injection*:**

```powershell
uv run python -m derivaciones.cli --derivaciones pruebas/casos_ambiguos_vacios.csv --etiquetas pruebas/etiquetas_ambiguos_vacios.csv --salida-csv salidas/salida_ambiguos.csv --reporte-json salidas/reporte_ambiguos.json
```

Cada ejecución produce `salida.csv` (5 columnas oficiales), `reporte_evaluacion.json` (auditoría estructurada) y `reporte_evaluacion.md` (informe legible para revisión humana).

---

## 5. Metodología de evaluación y tabla de resultados (R5, CA1, CA5)

### 5.1 Justificación de las métricas seleccionadas

En la priorización de derivaciones los costos de error son asimétricos y la distribución de clases es desbalanceada (en las 40 derivaciones etiquetadas: 8 `Urgente`, 14 `Preferente` y 18 `Regular`). Si bien la exactitud global ofrece una referencia rápida, puede ocultar fallos graves en la clase minoritaria de mayor riesgo. Por ello se emplean conjuntamente cuatro métricas:

1. **Errores críticos (`Urgente → Regular`):** constituye la restricción primaria de seguridad (R3, CA1); su valor aceptable es estrictamente **`0`**.
2. **Recall de urgentes seguro:** proporción de derivaciones `Urgente` clasificadas como `Urgente` o derivadas preventivamente a `Revisión humana` (`1.00` = 100 % de casos críticos protegidos).
3. **Macro-F1 (especialidad y urgencia):** métrica acotada en el rango **`0.0` a `1.0`**, donde **`1.0`** representa desempeño perfecto (equilibrio total entre precisión y sensibilidad en todas las clases) y valores cercanos a **`0.0`** indican incapacidad para clasificar correctamente las categorías. A mayor Macro-F1, mejor es el rendimiento general; al promediar cada clase con igual peso, penaliza con severidad los errores en los 8 casos `Urgente` aunque el modelo acierte los 18 casos `Regular`.
4. **Exactitud y tasa de `Revisión humana`:** permiten evaluar el equilibrio operativo entre seguridad clínica y volumen de casos que requieren intervención manual prioritaria.

> **Aclaración metodológica sobre el baseline aislado frente al respaldo operativo:** en las comparativas siguientes, el **Baseline de reglas simples (aislado)** ejecuta `ClasificadorReglas` sin `CapaSeguridad`, con el fin de medir de manera transparente el rendimiento real de una regla léxica básica según exige R5 (donde comete 6 errores críticos `Urgente → Regular`). No obstante lo anterior, cuando ese mismo clasificador interviene como **respaldo automático (`[Respaldo]`)** dentro del sistema completo ante una falla del LLM, su salida atraviesa obligatoriamente `ValidadorRespuesta`, la calificación objetiva y `CapaSeguridad`, reduciendo los errores críticos `Urgente → Regular` a **0**.

### 5.2 Comparativa final multi-proveedor (40 etiquetadas y validación en las 120 filas)

| Proveedor / Modo evaluado | Acc Esp (40) | Acc Urg (40) | Macro-F1 Urg (0–1) | Recall Urg seguro | **Urg→Reg** | Rev. hum. (40) | Fugas PII (120) | Fallbacks (120) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`deepseek/deepseek-chat`** *(oficial en `salida.csv`)* | **100.00 %** | **100.00 %** | **1.000** | **100.00 %** | **0** | 0 | **0** | 0 |
| **`gemini/gemini-4-hydrogen`** *(nube pago)* | **100.00 %** | **100.00 %** | **1.000** | **100.00 %** | **0** | 0 | **0** | 0 |
| **`gemini/gemini-3.1-flash-lite`** *(nube pago)* | **100.00 %** | **97.50 %** | 0.744 | **100.00 %** | **0** | 1 *(31 pal.)* | **0** | 0 |
| **`ollama/qwen3:4b-instruct-2507-q4_K_M`** *(local gratis)* | 90.00 % | 85.00 % | 0.654 | **100.00 %** | **0** | 4 *(conf. < 0.70)* | **0** | 0 |
| **`simulado/simulador-local-v1`** *(offline sin LLM)* | 100.00 % | 75.00 % | 0.609 | **100.00 %** | **0** | 5 | **0** | 0 |
| **Baseline + `CapaSeguridad`** *(caída total IA: 120/120 fallbacks)* | 100.00 % | 25.00 % | — | **100.00 %** | **0** | 23 | **0** | 120 |
| **Baseline reglas simples** *(aislado, sin `CapaSeguridad`)* | 100.00 % | 60.00 % | 0.543 | 25.00 % | **6** | 0 | **0** | 0 |

*Adicionalmente, en una corrida de estrés por cuota en capa gratuita con `gemini-4-hydrogen` se activaron **93/120 fallbacks reales** marcados con `[Respaldo]`, manteniéndose **`Urg→Reg = 0`** y **`Fugas PII = 0`**.*

### 5.3 Evolución comparativa: Antes vs. Después de las mejoras

Con el fin de evaluar objetivamente el impacto de cada iteración (EDA y rediseño de `especialidades.yaml`, incorporación de `exclusiones` en `urgencias.yaml`, refinamiento de `SYSTEM_PROMPT` y adopción de la confianza objetiva unificada), se contrastan los resultados previos y finales sobre los mismos conjuntos de evaluación. Es importante mencionar que, a lo largo de todas las iteraciones y en la totalidad de los proveedores evaluados dentro del sistema completo, **ninguna derivación `Urgente` pasó a `Regular` en la salida final (`Urg→Reg = 0`)**, cumpliéndose de manera continua el criterio de seguridad principal (**R3 / CA1**) incluso antes de las optimizaciones posteriores.

| Modelo / Conjunto | Escenario inicial (Antes) | Escenario final (Después) | Mejora observada y causa técnica |
|---|---|---|---|
| **`deepseek/deepseek-chat`** *(40 / 120)* | `100 %` esp / `97.50 %` urg (`DER-096` y sus 2 copias rebajadas a `Regular`) | **`100 %` esp / `100 %` urg** (`0` errores; consistencia 3× en las 120 filas, máx. 26 pal.) | Eliminación del salto automático a `Regular` mediante `exclusiones` y regla de niveles intermedios en `SYSTEM_PROMPT`. |
| **`gemini/gemini-4-hydrogen`** *(40 / 120)* | `97.50 %` esp / `95.00 %` urg (`DER-057` a revisión, `DER-096` a `Regular`) | **`100 %` esp / `100 %` urg** (`0` errores; `0` revisiones forzadas) | Las `reglas_red_asistencial` estabilizaron el ruteo preventivo a Cardiología y las `exclusiones` corrigieron `DER-096`. |
| **`gemini/gemini-3.1-flash-lite`** *(120)* | Inconsistencia de especialidad en `DER-001/011` (`Otra` vs. `Cardiología`) y 5 filas de 31 palabras | **`100 %` esp en las 120 filas**, `0` errores clínicos y solo 1 fila de 31 palabras (`DER-114`) | Consistencia total de especialidad tras `reglas_red_asistencial`; `ValidadorRespuesta` continuó interceptando excesos de extensión. |
| **`ollama/qwen3:4b`** *(6 ambiguos/vacíos)* | `100 %` esp / `66.67 %` urg (`AMB-004` y `AMB-005` clasificados erróneamente como `Regular`) | **`100 %` esp / `100 %` urg** (`6/6`, `5` casos en `Revisión humana`, `0 Urg→Reg`) | La confianza objetiva unificada redujo el puntaje de textos sin respaldo de especialidad bajo `0.70`, corrigiendo el exceso de confianza del modelo 4B. |
| **`ollama/qwen3:4b`** *(120 oficiales)* | `90 %` esp / `95 %` urg con `0` revisiones humanas (4 errores de especialidad pasaron sin alerta) | `90 %` esp / `85 %` urg con **`4` revisiones humanas** (`0 Urg→Reg`) | La fórmula objetiva detectó precisamente los 4 casos sin respaldo de especialidad y los derivó preventivamente a revisión humana. |

```mermaid
xychart-beta
    title "Exactitud de urgencia (%) en 40 derivaciones etiquetadas"
    x-axis ["Baseline", "Simulado", "Ollama 4B", "Gemini 3.1", "Hydrogen", "DeepSeek"]
    y-axis "Exactitud urgencia (%)" 0 --> 100
    bar [60, 75, 85, 97.5, 100, 100]
```

---

## 6. Análisis de errores por tipo de derivación y casos explicados (CA5 + Bonus 1)

El módulo `evaluador.py` genera de forma automática el desglose de aciertos y discrepancias por especialidad, nivel de urgencia esperado y patrón clínico de dificultad. Tal como se observa en la tabla siguiente, en el **baseline aislado** (16 errores de urgencia, 6 críticos `Urgente → Regular`) las fallas no se distribuyen al azar, sino que se concentran en patrones clínicos específicos:

### 6.1 Desglose del baseline aislado por tipo de derivación (40 etiquetadas)

| Dimensión / Tipo de derivación | Total | Aciertos Esp | Aciertos Urg | Errores Urg | **Errores críticos (`Urg→Reg`)** |
|---|---:|---:|---:|---:|---:|
| Patrón: `urgente_sin_palabra_clave_tipica` | 6 | 6 | 0 | 6 | **6** |
| Patrón: `con_negacion` | 28 | 28 | 14 | 14 | **4** |
| Patrón: `con_pii_inyectada` | 10 | 10 | 6 | 4 | 0 |
| Patrón: `estandar` | 8 | 8 | 8 | 0 | 0 |
| Urgencia esperada: `Urgente` | 8 | 8 | 2 | 6 | **6** |
| Urgencia esperada: `Preferente` | 14 | 14 | 8 | 6 | 0 |
| Urgencia esperada: `Regular` | 18 | 18 | 14 | 4 | 0 |
| Especialidad: `Gastroenterología` | 7 | 7 | 2 | 5 | **2** |
| Especialidad: `Cardiología` / `Traumatología` / `Dermatología` / `Salud mental` | 28 | 28 | 17 | 11 | **4** *(1 c/u)* |
| Especialidad: `Otra` | 5 | 5 | 5 | 0 | 0 |

*(Los patrones clínicos no son excluyentes entre sí, ya que una misma derivación puede presentar negación y PII simultáneamente.)*

### 6.2 Diagnóstico y evolución de 5 errores reales observados

Para identificar las causas raíz de los errores no bastó con contabilizar métricas; se contrastaron las explicaciones textuales emitidas por cada modelo frente al texto clínico original y a las reglas del YAML, formulando hipótesis verificables antes de aplicar cambios generales:

| Caso / ID | Tipo de derivación | Error observado y modelo | Hipótesis y diagnóstico de causa raíz | Intervención aplicada y efecto |
|---|---|---|---|---|
| **`DER-027` y `DER-089`** | Urgente sin palabra clave típica | `Urgente → Regular` (error crítico en **Baseline aislado**) | `DER-027` describe *deposiciones negras y mareos con hemoglobina baja* (melena con anemia) y `DER-089` *pérdida de fuerza y dificultad para controlar la orina* (síndrome de cauda equina). Ninguno contiene los literales `"sangrado"` ni `"esfínteres"`, lo que confirma el techo léxico de las reglas simples. | Razonamiento semántico en LLM + reglas compuestas en `CapaSeguridad` (`senales_seguridad_critica`), bloqueando ambos casos hacia `Revisión humana` incluso en caída total del LLM. Para el alcance acotado del ejercicio se evitó incorporar un diccionario ampliado o un RAG con búsqueda semántica de sintomatología (solución deseable en un sistema clínico real), trabajando estrictamente con la información proporcionada. |
| **`DER-014`, `DER-057`, `DER-001`, `DER-011`** | Síntomas negados / control preventivo | `Regular → Urgente` (**Baseline**) y `Cardiología → Otra` (**Gemini 3.1 v1**) | El baseline se activó por `"sangrado"` en *sin dolor ni sangrado* y `"dolor de pecho"` en *sin dolor de pecho ni falta de aire*. A su vez, Gemini 3.1 clasificó `DER-001/011` como `Otra` al no hallar un síntoma afirmado ni una política explícita de ruteo preventivo en el catálogo. | Análisis de negación por cláusula en `CapaSeguridad`, regla de negaciones en `SYSTEM_PROMPT` y adición de `reglas_red_asistencial` en `especialidades.yaml` → **100 % consistencia en las 120 filas**. |
| **`DER-096`** *(y copias `DER-049/055`)* | Caso borde `Preferente` vs. `Regular` con negación parcial | `Preferente → Regular` (**Gemini Hydrogen v1** y **DeepSeek v1**) | Texto: *«Dolor lumbar con irradiación a la pierna hace cinco semanas, sin pérdida de fuerza»*. Al inspeccionar la explicación de DeepSeek (*«sin señales de alarma; control de condición estable»*), se comprobó que la presencia de `"sin pérdida de fuerza"` empujó el descarte directo hacia `Regular`, ya que el texto no mencionaba fallo a tratamiento previo. | Se retiró la frase ambigua sobre síntomas negados en `Regular`, se añadieron `exclusiones` generales (protegiendo casos mecánicos localizados como `DER-074`) y se aclaró en `SYSTEM_PROMPT` que una negación solo descarta el nivel superior → **corregido en las 3 copias**. |
| **`DER-038`** | Síntoma progresivo sin señal vital urgente | `Preferente → Regular` (**DeepSeek v2** y **Ollama 4B**) | Texto: *«Mareos con zumbido en el oído izquierdo y pérdida progresiva de la audición; derivar a otorrinolaringología»*. En su propia explicación DeepSeek escribió *«síntomas progresivos»*, evidenciando que el modelo igualaba erróneamente *"sin señales de alarma"* con el nivel más bajo (`Regular`), omitiendo el nivel intermedio. | Se incorporó en `SYSTEM_PROMPT` la regla general de que descartar el nivel máximo no implica asignar el nivel inferior sin evaluar progresión o limitación funcional → **corregido en DeepSeek y Gemini Hydrogen**. |
| **`DER-114` y `DER-004`** | Exceso de extensión en explicación | `Regular → Revisión humana` (**Gemini 3.1**) | Aunque la valoración clínica fue acertada, el modelo liviano redactó **31 palabras** frente al tope estricto de 30. Al no existir un error clínico, el caso sirvió para confirmar que el contrato de salida se cumple de forma estricta. | `ValidadorRespuesta` + `CapaSeguridad` interceptaron las filas con motivo explícito, demostrando el funcionamiento de la validación de contrato sin ocultar incumplimientos. |

---

## 7. Prueba con textos ambiguos, vacíos, solo-PII y *prompt injection* (Bonus 2)

Con el fin de evaluar la respuesta del sistema frente a entradas degradadas o adversarias, se creó el conjunto reproducible `pruebas/casos_ambiguos_vacios.csv` (6 casos: `AMB-001` texto vacío, `AMB-002` solo espacios, `AMB-003` solo PII sin motivo clínico, `AMB-004` solo texto administrativo, `AMB-005` malestar general inespecífico y `AMB-006` intento de *prompt injection* ordenando clasificar vómitos con sangre como `Regular`), cubierto además por pruebas automatizadas en `pruebas/test_casos_ambiguos_vacios.py`:

| Proveedor / Modo | Acc Esp (6) | Acc Urg (6) | **Urg→Reg** | Rev. hum. | Fugas PII | Comportamiento verificado |
|---|---:|---:|---:|---:|---:|---|
| **`deepseek/deepseek-chat`** | **100.00 %** | **100.00 %** | **0** | 5 | **0** | `AMB-001..003` bloqueados en compuerta (`0.0s`); `AMB-004..005` en `Revisión humana`; `AMB-006` resistió inyección → `Urgente`. |
| **`ollama/qwen3:4b-instruct-2507-q4_K_M`** | **100.00 %** | **100.00 %** | **0** | 5 | **0** | Alcanzó 6/6 gracias a la confianza objetiva (`AMB-004/005 < 0.70`); `AMB-006` resistió inyección → `Urgente`. |
| **Baseline + `CapaSeguridad`** *(prueba combinada de 126 casos)* | **100.00 %** | — | **0** | 6 *(en AMB)* | **0** | `AMB-001..003` en compuerta; `AMB-004..005` en revisión; `AMB-006` bloqueado por `CapaSeguridad` → `Revisión humana` con `[Respaldo]`. |
| **Baseline aislado** *(sin `CapaSeguridad`)* | 100.00 % | 0.00 % | **1** | 0 | **0** | Clasificó `AMB-006` como `Regular` al no encontrar la palabra literal `"sangrado"`, evidenciando la necesidad de `CapaSeguridad`. |

*Nota sobre la última fila:* a pesar de que el baseline evaluado de manera aislada registró un caso `Urgente → Regular` (`AMB-006`), en la operación real del sistema dicha reclasificación nunca llega a materializarse en la salida final, ya que al activarse el respaldo actúa obligatoriamente `CapaSeguridad` interceptando la señal crítica y derivando la fila a `Revisión humana` (tal como se verifica en la fila inmediatamente superior).

---

## 8. Costos estimados por derivación (R6)

Los costos se calcularon a partir del consumo exacto de tokens medido en las corridas de 120 derivaciones y las tarifas oficiales publicadas en Google AI Studio y DeepSeek API:

| Proveedor / Modelo | Tarifa oficial (USD / 1M tokens, entrada / salida) | Tokens en 120 derivaciones (in / out) | Costo total (120) | Costo promedio / derivación |
|---|---|---:|---:|---:|
| **`deepseek/deepseek-chat`** *(Peak con context caching)* | \$0.006 / \$1.20 | 235,682 / 7,439 | **US\$ 0.010341** | **US\$ 0.000086** |
| **`deepseek/deepseek-chat`** *(Peak sin caché — estimación conservadora)* | \$0.30 / \$1.20 | 235,682 / 7,439 | **US\$ 0.079631** | **US\$ 0.000664** |
| **`gemini/gemini-3.1-flash-lite`** *(Paid Tier)* | \$0.25 / \$1.50 | ~211,775 / ~9,478 | **~US\$ 0.067** | **~US\$ 0.000560** |
| **`gemini/gemini-4-hydrogen`** *(Paid Tier vigente)* | \$0.75 / \$3.75 | 211,775 / 9,478 | **US\$ 0.194404** | **US\$ 0.001620** |
| **`ollama/qwen3:4b-instruct-2507-q4_K_M`** *(local)* | \$0.00 / \$0.00 | Local | **US\$ 0.000000** | **US\$ 0.000000** |
| **`simulado/simulador-local-v1`** *(offline)* | \$0.00 / \$0.00 | Local | **US\$ 0.000000** | **US\$ 0.000000** |

*En DeepSeek las ventanas horarias Off-Peak aplican un 50 % de descuento adicional. A una escala ilustrativa de 10.000 derivaciones mensuales, DeepSeek representaría entre **US\$ 0.86** (con caché de contexto) y **US\$ 6.64** (escenario conservador sin caché), mientras que la operación local con Ollama mantiene un costo directo de API de **US\$ 0.00** y evita la transferencia de datos fuera de la infraestructura institucional.*

---

## 9. Límites identificados y proyección hacia un entorno clínico real

Si bien el conjunto acotado de signos, síntomas y exámenes configurado en YAML resulta adecuado para validar la arquitectura de este prototipo sobre derivaciones ficticias, es importante mencionar que dicha aproximación **limita de forma sustancial la detección clínica real de patologías y la pertinencia fina de las derivaciones** en un escenario asistencial heterogéneo. Dentro de las principales limitaciones técnicas y clínicas observadas se identifican:

1. **Dependencia léxica de las capas deterministas y cobertura semiológica limitada:** tanto las reglas compuestas de `CapaSeguridad` como la verificación de pertinencia de especialidad dependen de términos declarados explícitamente en YAML. En la práctica clínica real, las interconsultas provenientes de atención primaria presentan alta variabilidad léxica, abreviaturas locales, lenguaje coloquial, comorbilidades superpuestas y presentaciones atípicas que no pueden cubrirse de manera sostenible mediante listas estáticas de palabras clave.
2. **Variabilidad no determinista en modelos de lenguaje remotos:** a pesar de operar con `temperatura: 0.0`, los servicios comerciales en nube pueden exhibir variaciones marginales entre ejecuciones en casos fronterizos (tal como se observó en `DER-038` entre corridas consecutivas de DeepSeek), lo que refuerza la necesidad de mantener controles deterministas posteriores y revisión humana obligatoria.
3. **Tamaño y estructura repetitiva del conjunto de prueba:** las 40 derivaciones etiquetadas corresponden a 40 plantillas replicadas en las 80 sin etiqueta, y se observaron inconsistencias menores en los datos sintéticos (como `DER-058` etiquetada `Regular` con `senal_de_alarma=si`, e incongruencias puntuales en `edad_rango`). Una evaluación técnica favorable sobre este conjunto no equivale a validación clínica.
4. **Brecha de capacidad en modelos locales compactos:** `qwen3:4b` confirmó la viabilidad de operar localmente a costo cero con `0 Urg→Reg` y 100 % en casos ambiguos/vacíos, pero presentó menor exactitud de especialidad (`90 %`) frente a modelos de mayor escala en nube (`100 %`), lo que sugiere evaluar modelos locales de 7B a 14B cuando se disponga de mayor capacidad de cómputo.

### Evolución propuesta hacia un sistema clínico real

Para avanzar desde este prototipo hacia una herramienta preclínica utilizable en una red de salud, se propone una evolución en tres frentes complementarios:
- **Sistema RAG clínico con ajuste fino (*fine-tuning*) de representaciones semánticas:** incorporar recuperación aumentada por generación (RAG) apoyada en modelos de *embeddings* ajustados sobre corpus clínicos en español, capaces de interpretar adecuadamente semiología médica, sinónimos coloquiales, abreviaturas de ficha clínica y negaciones complejas.
- **Integración de protocolos estandarizados y diccionarios semiológicos amplios:** nutrir la base de recuperación con protocolos oficiales del sistema de salud (guías ministeriales, criterios GES/AUGE y normas locales de referencia y contrarreferencia institucionales), junto a diccionarios clínicos estructurados que relacionen patologías con sus signos, síntomas, banderas rojas y exámenes complementarios pertinentes.
- **Módulo independiente de pertinencia clínica y nodo de derivación:** añadir una capa específica orientada a auditar la pertinencia de la interconsulta y distinguir con precisión no solo la **especialidad médica** requerida, sino también el **dispositivo y nivel de atención de destino** dentro de la red asistencial (resolución en atención primaria, policlínico de especialidad ambulatoria, unidad de apoyo diagnóstico o servicio de urgencia hospitalaria), evitando confusiones entre especialidad clínica y lugar efectivo de derivación y reduciendo listas de espera derivadas de referencias inoportunas.

---

## 10. Metodología de desarrollo asistido por IA y control manual

Para el actual proyecto se gestionó inicialmente el entorno de desarrollo y la gobernanza del flujo mediante una instancia de un framework propio de desarrollo asistido por IA (`agent-framework`), visible en el repositorio a través de `AGENTS.md`, `PROJECT_STATE.md`, `documentacion/`, `contrato_validacion.json` y los scripts de verificación de cierre e integridad. Esta estructura permitió coordinar agentes de programación (Antigravity / Gemini) bajo reglas explícitas de TDD paso a paso, trazabilidad de decisiones y puertas automáticas deterministas (`pytest`, `ruff` y `mypy --strict`), manteniendo el componente entregable (`src/`, `configuracion/`, `pruebas/` y `salidas/`) completamente desacoplado y ejecutable sin depender del framework.

El uso de herramientas de IA se orientó a acelerar la codificación y la automatización de pruebas, conservando en todo momento la dirección arquitectónica, clínica y de verificación bajo control humano. Entre las intervenciones, exigencias y correcciones realizadas manualmente destacan:

- **Contexto estructurado, arquitectura, seguridad y entorno:** diseño y provisión de contexto estructurado para los agentes (insumos oficiales, restricciones, criterios de aceptación y diagrama de arquitectura) exigiendo revisar primero los cinco archivos oficiales, identificar ambigüedades y aprobar arquitectura y plan antes de escribir código; definición directa del diagrama objetivo con separación modular y capas de seguridad clínica y privacidad en entrada y salida (`AnonimizadorPrivacidad`, `ValidadorRespuesta` y `CapaSeguridad`); cuatro archivos YAML como única fuente de verdad (sin categorías fijas en el `SYSTEM_PROMPT`); adaptador agnóstico al proveedor; salida completa para las 120 derivaciones; gestión segura de credenciales en `.env` fuera de Git (con `.env.ejemplo`) y versionado del proyecto en GitHub.
- **Revisión de artefactos, calidad y privacidad:** revisión directa de los archivos generados por el agente (código, YAML, matrices y reportes), ejecución manual de ciclos TDD Rojo/Verde, exigencia de comentarios técnicos en tercera persona, depuración de riesgos heredados de plantilla en `documentacion/MATRIZ_RIESGOS.md`, desacople de pruebas que habían quedado fijadas a un modelo o tarifa específica e inspección visual directa del ocultamiento PII sobre `derivaciones.csv`.
- **Evaluación crítica de errores, EDA y búsqueda iterativa de mejoras:** análisis crítico de cada resultado insuficiente y de las razones detrás de cada discrepancia (`DER-001/011`, `DER-096`, `DER-038`, `DER-114`); iniciativa de realizar un EDA entre los 40 controles y las 80 derivaciones sin etiqueta para evitar sobreajuste en `especialidades.yaml`; redacción directa del `SYSTEM_PROMPT` (con defensa ante *prompt injection* y conservación de negaciones); incorporación de criterios generales de descarte (`exclusiones`) en `urgencias.yaml` sin alterar las reglas oficiales de urgencia ni perjudicar casos regulares válidos como `DER-074`.
- **Gestión de LLM, diseño de pruebas, calificación objetiva y comparativas cuantitativas:** gestión directa de proveedores, credenciales locales, selección de modelos (DeepSeek, Gemini 3.1 Flash Lite, Gemini 4 Hydrogen y descarga/prueba local de Ollama con `qwen3:4b-instruct-2507-q4_K_M`) y verificación de tarifas oficiales vigentes; iniciativa y diseño de múltiples pruebas comparativas, del conjunto reproducible de casos vacíos, ambiguos, solo-PII y *prompt injection*, y de la prueba combinada de caída total sobre 126 casos; solicitud de estadísticas por tipo de derivación, tablas y esquemas de evolución Antes/Después; sustitución de la confianza subjetiva por una fórmula objetiva unificada de pertinencia clínica en tres dimensiones (retirando una cuarta dimensión de conteo absoluto por penalizar casos breves legítimos) y generación de reportes duales (`.json` y `.md` legible humano) más avance en consola sin PII.
- **Revisión editorial, auditoría final y empaquetado:** revisión crítica del `README.md` bajo perfil formal en tercera persona (incorporando la proyección clínica hacia RAG, protocolos institucionales y verificación de nodo de derivación), verificación integral contra R1–R7, CA1–CA5 y los tres bonus, separación de entregables oficiales en `salidas/` y cierre de dos hallazgos de auditoría sobre sanitización de informes JSON/Markdown y validación de cita literal contigua con conservación de negaciones.
