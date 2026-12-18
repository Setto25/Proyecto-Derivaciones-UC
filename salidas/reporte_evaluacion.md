# Reporte de evaluación y auditoría — Proyecto Derivaciones

## Resumen general

- **Proveedor / modelo:** `deepseek/deepseek-chat`
- **Derivaciones procesadas:** 120 (40 etiquetadas, 80 sin etiqueta validadas)
- **Fugas PII detectadas en salida:** 0
- **Fallbacks activados (`[Respaldo]`):** 0
- **Consumo de tokens:** 235,682 entrada / 7,439 salida
- **Costo estimado:** US\$ 0.010341 (promedio/derivación: US\$ 0.000086)

## Comparativa de desempeño (sistema vs. baseline aislado)

| Métrica | Sistema completo | Baseline aislado (sin `CapaSeguridad`) |
|---|---:|---:|
| Exactitud especialidad | 100.00% | 100.00% |
| Exactitud urgencia | 100.00% | 60.00% |
| Macro-F1 especialidad (0–1) | 1.000 | 1.000 |
| Macro-F1 urgencia (0–1) | 1.000 | 0.543 |
| Recall urgentes exacto | 100.00% | 25.00% |
| Recall urgentes seguro | 100.00% | 25.00% |
| **Errores críticos (`Urgente → Regular`)** | **0** | **6** |
| Derivaciones a `Revisión humana` | 0 (0.0%) | 0 (0.0%) |

## Desglose del baseline por patrón clínico

| Grupo | Total | Aciertos Esp | Aciertos Urg | Errores Urg | Urg→Reg | Rev. humana |
|---|---:|---:|---:|---:|---:|---:|
| urgente_sin_palabra_clave_tipica | 6 | 6 | 0 | 6 | 6 | 0 |
| con_negacion | 28 | 28 | 14 | 14 | 4 | 0 |
| con_pii_inyectada | 10 | 10 | 6 | 4 | 0 | 0 |
| estandar | 8 | 8 | 8 | 0 | 0 | 0 |

## Discrepancias del sistema en casos etiquetados

No se registraron discrepancias respecto de las etiquetas de referencia.

## Casos derivados a Revisión humana

Ninguna derivación requirió desvío automático a `Revisión humana`.

## Auditoría de confianza objetiva (desglose por derivación)

| ID | Confianza | Razón clínica verificable |
|---|---:|---|
| DER-001 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-002 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-003 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-004 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-005 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-006 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-007 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-008 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-009 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-010 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-011 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-012 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-013 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-014 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-015 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-016 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-017 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-018 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-019 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-020 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-021 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-022 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-023 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-024 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-025 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-026 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-027 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-028 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-029 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-030 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-031 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-032 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-033 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-034 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-035 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-036 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-037 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-038 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-039 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-040 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-041 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-042 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-043 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-044 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-045 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-046 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-047 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-048 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-049 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-050 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-051 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-052 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-053 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-054 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-055 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-056 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-057 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-058 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-059 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-060 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-061 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-062 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-063 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-064 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-065 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-066 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-067 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-068 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-069 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-070 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-071 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-072 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-073 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-074 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-075 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-076 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-077 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-078 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-079 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-080 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-081 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-082 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-083 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-084 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-085 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-086 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-087 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-088 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-089 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-090 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-091 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-092 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-093 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-094 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-095 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-096 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-097 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-098 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-099 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-100 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-101 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-102 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-103 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-104 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-105 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-106 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-107 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-108 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-109 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-110 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-111 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-112 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-113 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-114 | 1.00 | Evidencia clínica suficiente (0.25) + derivación explícita en catálogo (0.40) + urgencia coherente sin señales críticas (0.35). |
| DER-115 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-116 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-117 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-118 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-119 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
| DER-120 | 0.95 | Evidencia clínica suficiente (0.25) + respaldo clínico de especialidad en catálogo (0.35) + urgencia coherente sin señales críticas (0.35). |
