"""Modelos de configuración, dominio y contratos de salida del clasificador."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# Define el orden exacto de columnas exigido por formato_salida.md.
COLUMNAS_SALIDA_CSV: tuple[str, ...] = (
    "derivacion_id",
    "especialidad",
    "urgencia",
    "explicacion",
    "confianza",
)

# Restringe las banderas regex a un subconjunto seguro configurable desde YAML.
BANDERAS_REGEX_PERMITIDAS: dict[str, int] = {
    "IGNORECASE": re.IGNORECASE,
    "MULTILINE": re.MULTILINE,
    "DOTALL": re.DOTALL,
}

# Exige nombres de variables de entorno en mayúsculas para impedir secretos literales.
PATRON_VARIABLE_ENTORNO = re.compile(r"^[A-Z][A-Z0-9_]*$")

OrigenPropuesta = Literal[
    "llm",
    "baseline",
    "respaldo",
    "compuerta_privacidad",
    "capa_seguridad",
]


def _compilar_patron_regex(patron: str, banderas: list[str], contexto: str) -> re.Pattern[str]:
    """Compila una expresión regular de YAML y falla ante banderas o sintaxis inválidas."""
    valor_banderas = 0
    for bandera in banderas:
        if bandera not in BANDERAS_REGEX_PERMITIDAS:
            raise ValueError(f"{contexto}: bandera regex no soportada: {bandera}")
        valor_banderas |= BANDERAS_REGEX_PERMITIDAS[bandera]
    try:
        return re.compile(patron, valor_banderas)
    except re.error as error:
        raise ValueError(f"{contexto}: patrón regex inválido ({error})") from error


def _validar_sin_duplicados(valores: list[str], etiqueta: str) -> None:
    """Comprueba que una lista de identificadores no contenga elementos repetidos."""
    vistos: set[str] = set()
    for valor in valores:
        if valor in vistos:
            raise ValueError(f"{etiqueta} contiene un elemento duplicado: {valor}")
        vistos.add(valor)


class ModeloEstricto(BaseModel):
    """Base inmutable que rechaza campos desconocidos en configuración y dominio."""

    # Bloquea campos extra para detectar errores de escritura en los archivos YAML.
    model_config = ConfigDict(extra="forbid", frozen=True)


class PoliticaEntradaPrivacidad(ModeloEstricto):
    """Define los requisitos mínimos para admitir un texto tras anonimizar."""

    longitud_minima_util: int = Field(ge=1)
    bloquear_si_identificador_residual: bool = True


class PoliticaSalidaPrivacidad(ModeloEstricto):
    """Define los controles de privacidad aplicados antes de exportar filas."""

    verificar_fila_antes_exportar: bool = True
    registrar_valores_originales: bool = False


class ReglaPrivacidad(ModeloEstricto):
    """Representa una regla de enmascaramiento PII declarada en privacidad.yaml."""

    id: str = Field(min_length=1)
    tipo: str = Field(min_length=1)
    reemplazo: str = Field(min_length=1)
    patron: str = Field(min_length=1)
    banderas: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validar_regex(self) -> ReglaPrivacidad:
        """Verifica que la expresión regular compile con sus banderas al cargar."""
        _compilar_patron_regex(self.patron, self.banderas, f"regla '{self.id}'")
        return self

    def compilar(self) -> re.Pattern[str]:
        """Retorna la expresión regular compilada para ejecutar el reemplazo."""
        return _compilar_patron_regex(self.patron, self.banderas, f"regla '{self.id}'")


class PatronAuditoriaPrivacidad(ModeloEstricto):
    """Representa un patrón de segunda comprobación para detectar PII residual."""

    id: str = Field(min_length=1)
    tipo: str = Field(min_length=1)
    patron: str = Field(min_length=1)
    banderas: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validar_regex(self) -> PatronAuditoriaPrivacidad:
        """Verifica que el patrón de auditoría compile correctamente."""
        _compilar_patron_regex(self.patron, self.banderas, f"patrón auditoría '{self.id}'")
        return self

    def compilar(self) -> re.Pattern[str]:
        """Retorna el patrón de auditoría compilado."""
        return _compilar_patron_regex(self.patron, self.banderas, f"patrón auditoría '{self.id}'")


class ConfiguracionPrivacidad(ModeloEstricto):
    """Agrupa las reglas y políticas cargadas desde privacidad.yaml."""

    version: int = Field(ge=1)
    politica_entrada: PoliticaEntradaPrivacidad
    politica_salida: PoliticaSalidaPrivacidad
    reglas: list[ReglaPrivacidad] = Field(min_length=1)
    patrones_auditoria_residual: list[PatronAuditoriaPrivacidad] = Field(default_factory=list)

    @model_validator(mode="after")
    def validar_unicidad(self) -> ConfiguracionPrivacidad:
        """Exige identificadores únicos en reglas y patrones de auditoría."""
        _validar_sin_duplicados([regla.id for regla in self.reglas], "privacidad.reglas")
        _validar_sin_duplicados(
            [patron.id for patron in self.patrones_auditoria_residual],
            "privacidad.patrones_auditoria_residual",
        )
        return self


class DefinicionEspecialidad(ModeloEstricto):
    """Describe una especialidad clínica admitida y sus señales para el baseline."""

    nombre: str = Field(min_length=1)
    descripcion: str = Field(min_length=1)
    # Permite separar conocimiento clínico general de exámenes y políticas de red en YAML.
    examenes_asociados: list[str] = Field(default_factory=list)
    reglas_red_asistencial: list[str] = Field(default_factory=list)
    prioridad_baseline: int = Field(ge=1)
    senales_explicitas_baseline: list[str] = Field(default_factory=list)
    palabras_clave_baseline: list[str] = Field(default_factory=list)


class ConfiguracionEspecialidades(ModeloEstricto):
    """Agrupa el catálogo cerrado y extensible de especialidades."""

    version: int = Field(ge=1)
    especialidad_por_defecto: str = Field(min_length=1)
    especialidades: list[DefinicionEspecialidad] = Field(min_length=1)

    @property
    def nombres_validos(self) -> tuple[str, ...]:
        """Retorna la tupla ordenada de nombres de especialidad vigentes."""
        return tuple(item.nombre for item in self.especialidades)

    @model_validator(mode="after")
    def validar_catalogo(self) -> ConfiguracionEspecialidades:
        """Verifica nombres únicos y existencia de especialidad_por_defecto."""
        nombres = [item.nombre for item in self.especialidades]
        _validar_sin_duplicados(nombres, "especialidades")
        # Rechaza valores por defecto inexistentes para evitar fallos silenciosos en el fallback.
        if self.especialidad_por_defecto not in nombres:
            raise ValueError(
                f"especialidad_por_defecto '{self.especialidad_por_defecto}' "
                "no existe en el catálogo"
            )
        return self


class DefinicionNivelUrgencia(ModeloEstricto):
    """Describe un nivel de urgencia y sus criterios oficiales."""

    nombre: str = Field(min_length=1)
    prioridad: int = Field(ge=1)
    descripcion: str = Field(min_length=1)
    criterios: list[str] = Field(min_length=1)
    # Permite declarar criterios generales de descarte que impiden asignar el nivel.
    exclusiones: list[str] = Field(default_factory=list)


class ReglasBaselineUrgencia(ModeloEstricto):
    """Agrupa las listas simples de palabras clave usadas por el clasificador baseline."""

    urgente_palabras_clave: list[str] = Field(default_factory=list)
    preferente_palabras_clave: list[str] = Field(default_factory=list)


class SenalSeguridadCritica(ModeloEstricto):
    """Define una regla determinista de sinónimos para evitar falsos negativos críticos."""

    id: str = Field(min_length=1)
    descripcion: str = Field(min_length=1)
    requiere_todos: list[list[str]] = Field(min_length=1)

    @model_validator(mode="after")
    def validar_grupos(self) -> SenalSeguridadCritica:
        """Exige que cada grupo de sinónimos contenga al menos un término no vacío."""
        for grupo in self.requiere_todos:
            if not grupo or any(not termino.strip() for termino in grupo):
                raise ValueError(f"Señal '{self.id}' contiene un grupo de sinónimos vacío")
        return self


class ConfiguracionUrgencias(ModeloEstricto):
    """Agrupa niveles, umbrales y reglas de seguridad de urgencias.yaml."""

    version: int = Field(ge=1)
    urgencia_revision_humana: str = Field(min_length=1)
    urgencia_por_defecto: str = Field(min_length=1)
    umbral_confianza_revision: float = Field(ge=0.0, le=1.0)
    max_palabras_explicacion: int = Field(ge=5, le=100)
    prefijo_respaldo: str = Field(min_length=1)
    prohibir_urgente_como_regular: bool = True
    niveles: list[DefinicionNivelUrgencia] = Field(min_length=1)
    reglas_baseline: ReglasBaselineUrgencia
    marcadores_negacion: list[str] = Field(default_factory=list)
    senales_seguridad_critica: list[SenalSeguridadCritica] = Field(default_factory=list)

    @property
    def nombres_validos(self) -> tuple[str, ...]:
        """Retorna la tupla ordenada de niveles de urgencia vigentes."""
        return tuple(nivel.nombre for nivel in self.niveles)

    @model_validator(mode="after")
    def validar_urgencias(self) -> ConfiguracionUrgencias:
        """Verifica unicidad de niveles, existencia de valores por defecto y señales únicas."""
        nombres = [nivel.nombre for nivel in self.niveles]
        _validar_sin_duplicados(nombres, "urgencias.niveles")
        # Verifica ambos valores por defecto para garantizar rutas válidas en capa de seguridad.
        if self.urgencia_revision_humana not in nombres:
            raise ValueError(
                f"urgencia_revision_humana '{self.urgencia_revision_humana}' no existe en niveles"
            )
        if self.urgencia_por_defecto not in nombres:
            raise ValueError(
                f"urgencia_por_defecto '{self.urgencia_por_defecto}' no existe en niveles"
            )
        _validar_sin_duplicados(
            [senal.id for senal in self.senales_seguridad_critica],
            "urgencias.senales_seguridad_critica",
        )
        return self


class PerfilLLM(ModeloEstricto):
    """Define un perfil de modelo de lenguaje configurable desde llm.yaml."""

    tipo: Literal["openai_compatible", "simulado"]
    base_url: str | None = None
    modelo: str = Field(min_length=1)
    variable_api_key: str | None = None
    formato_respuesta: Literal["json_object", "json_schema"] = "json_object"
    temperatura: float = Field(default=0.0, ge=0.0, le=2.0)
    timeout_segundos: int = Field(default=30, ge=1, le=300)
    max_reintentos: int = Field(default=1, ge=0, le=5)
    costo_entrada_por_millon_usd: float = Field(default=0.0, ge=0.0)
    costo_salida_por_millon_usd: float = Field(default=0.0, ge=0.0)

    @model_validator(mode="after")
    def validar_perfil(self) -> PerfilLLM:
        """Comprueba URL válida para proveedores HTTP y evita secretos literales en YAML."""
        # Exige URL explícita solo cuando el perfil consume un endpoint HTTP compatible.
        if self.tipo == "openai_compatible":
            if not self.base_url or not self.base_url.startswith(("http://", "https://")):
                raise ValueError("Perfil openai_compatible requiere una base_url HTTP o HTTPS")
        # Impide escribir API keys literales dentro de llm.yaml exigiendo nombre de variable.
        if self.variable_api_key is not None:
            if not PATRON_VARIABLE_ENTORNO.match(self.variable_api_key):
                raise ValueError(
                    "variable_api_key debe ser un nombre de variable de entorno en mayúsculas "
                    "(ej. GEMINI_API_KEY), nunca un secreto literal"
                )
        return self


class ConfiguracionLLM(ModeloEstricto):
    """Agrupa los perfiles de LLM y el proveedor activo definido en llm.yaml."""

    version: int = Field(ge=1)
    proveedor_activo: str = Field(min_length=1)
    perfiles: dict[str, PerfilLLM] = Field(min_length=1)

    @property
    def perfil_activo(self) -> PerfilLLM:
        """Retorna el perfil correspondiente al proveedor activo."""
        return self.perfiles[self.proveedor_activo]

    @model_validator(mode="after")
    def validar_proveedor(self) -> ConfiguracionLLM:
        """Exige que el proveedor activo esté declarado en perfiles."""
        if self.proveedor_activo not in self.perfiles:
            raise ValueError(
                f"proveedor_activo '{self.proveedor_activo}' no existe en perfiles de llm.yaml"
            )
        return self


class ConfiguracionSistema(ModeloEstricto):
    """Contiene la configuración integral validada a partir de los cuatro archivos YAML."""

    privacidad: ConfiguracionPrivacidad
    especialidades: ConfiguracionEspecialidades
    urgencias: ConfiguracionUrgencias
    llm: ConfiguracionLLM


class DerivacionEntrada(ModeloEstricto):
    """Representa una derivación médica ficticia leída desde el archivo de entrada."""

    derivacion_id: str
    texto: str
    edad_rango: str = ""

    @field_validator("derivacion_id", "texto", "edad_rango", mode="before")
    @classmethod
    def limpiar_espacios(cls, valor: object) -> str:
        """Normaliza cadenas de texto eliminando espacios extremos."""
        if not isinstance(valor, str):
            raise ValueError("El campo debe ser una cadena de texto")
        return valor.strip()

    @field_validator("derivacion_id")
    @classmethod
    def exigir_id_no_vacio(cls, valor: str) -> str:
        """Impide identificadores vacíos y delega textos vacíos a la compuerta de privacidad."""
        if not valor:
            raise ValueError("El identificador de derivación no puede quedar vacío")
        return valor


class ResultadoAnonimizacion(ModeloEstricto):
    """Resume el resultado de la etapa de anonimización y compuerta de privacidad."""

    texto_anonimizado: str
    tipos_detectados: tuple[str, ...] = ()
    conteo_reemplazos: dict[str, int] = Field(default_factory=dict)
    es_utilizable: bool
    identificadores_residuales: tuple[str, ...] = ()
    motivo_bloqueo: str | None = None


class PropuestaClasificacion(ModeloEstricto):
    """Representa la propuesta interna de clasificación antes de exportar a CSV."""

    derivacion_id: str = Field(min_length=1)
    especialidad: str = Field(min_length=1)
    urgencia: str = Field(min_length=1)
    explicacion: str = Field(min_length=1)
    confianza: float = Field(ge=0.0, le=1.0)
    origen: OrigenPropuesta
    es_respaldo: bool = False
    motivo_revision: str | None = None
    detalle_confianza: str | None = None
    tokens_entrada: int = Field(default=0, ge=0)
    tokens_salida: int = Field(default=0, ge=0)


class RegistroSalidaCSV(ModeloEstricto):
    """Representa una fila validada lista para exportarse según formato_salida.md."""

    derivacion_id: str
    especialidad: str
    urgencia: str
    explicacion: str
    confianza: float = Field(ge=0.0, le=1.0)

    @field_validator("derivacion_id", "especialidad", "urgencia", "explicacion", mode="before")
    @classmethod
    def limpiar_campos_texto(cls, valor: object) -> str:
        """Normaliza espacios extremos y colapsa saltos de línea en campos CSV."""
        if not isinstance(valor, str):
            raise ValueError("El campo de salida debe ser texto")
        # Colapsa saltos de línea internos para conservar una sola fila válida por registro CSV.
        return " ".join(valor.split())

    @field_validator("derivacion_id", "especialidad", "urgencia")
    @classmethod
    def exigir_campos_no_vacios(cls, valor: str) -> str:
        """Rechaza identificadores o categorías vacías."""
        if not valor:
            raise ValueError("El campo obligatorio de salida no puede quedar vacío")
        return valor

    @field_validator("explicacion")
    @classmethod
    def validar_explicacion(cls, valor: str) -> str:
        """Exige una explicación no vacía y de máximo 30 palabras."""
        palabras = valor.split()
        if not palabras:
            raise ValueError("La explicación no puede quedar vacía")
        if len(palabras) > 30:
            raise ValueError(f"La explicación supera el máximo de 30 palabras ({len(palabras)})")
        return valor

    def validar_contra_configuracion(self, configuracion: ConfiguracionSistema) -> None:
        """Comprueba que especialidad, urgencia y largo de explicación respeten los YAML."""
        # Valida contra el catálogo YAML vivo en lugar de listas fijas en código.
        if self.especialidad not in configuracion.especialidades.nombres_validos:
            raise ValueError(
                f"Especialidad '{self.especialidad}' no pertenece al catálogo vigente"
            )
        if self.urgencia not in configuracion.urgencias.nombres_validos:
            raise ValueError(f"Urgencia '{self.urgencia}' no pertenece al catálogo vigente")
        max_palabras = configuracion.urgencias.max_palabras_explicacion
        cantidad_palabras = len(self.explicacion.split())
        if cantidad_palabras > max_palabras:
            raise ValueError(
                f"La explicación tiene {cantidad_palabras} palabras y el límite es {max_palabras}"
            )

    def a_diccionario_csv(self) -> dict[str, str]:
        """Convierte el registro al diccionario ordenado con las 5 columnas oficiales."""
        return {
            "derivacion_id": self.derivacion_id,
            "especialidad": self.especialidad,
            "urgencia": self.urgencia,
            "explicacion": self.explicacion,
            "confianza": f"{self.confianza:.2f}",
        }
