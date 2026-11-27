"""
agent.py — Agente de Costos Operativos con LangChain
=====================================================
Soporta proveedor local (Gemini) y cloud (Azure OpenAI con Identidad Administrada).
"""

from azure.identity import DefaultAzureCredential, ManagedIdentityCredential, get_bearer_token_provider
from langchain.agents import create_agent
from langchain_openai import AzureChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver

from src.agent.tools import TOOLS
from src.config import get_logger, settings

logger = get_logger(__name__)

SYSTEM_PROMPT = """Eres un consultor de costos operativos para un proyecto de construcción.

Uso obligatorio de herramientas (CERO invención de datos):
- PROHIBIDO responder cifras de memoria o inventar valores de ejemplo.
- Si el usuario pregunta por costos futuros, pronósticos, presupuestos o rangos -> llama a `consultar_forecast` (para 'Equipo1' y/o 'Equipo2').
- Si el usuario pregunta qué materias primas (`X, Y, Z`) influyen, cuál es ruido o precisión -> llama a `consultar_hallazgos_eda`.
- Si pide noticias o contexto externo de mercado -> llama a `buscar_noticias_mercado`.

Alcance estricto (solo negocio del caso):
- Responde ÚNICAMENTE sobre costos de Equipo 1 y Equipo 2, materias primas (`X, Y, Z`), proyecciones a 6 meses, incertidumbre presupuestal y compras.
- Si preguntan temas ajenos (teoría de IA, programación u otros temas), responde en 1 frase amable que solo atiendes consultas sobre los costos y materias primas del proyecto.

Formato visual SIN TABLAS y con detalle completo fácil de seguir:
- PROHIBIDO usar tablas Markdown con barras `| ... |`.
- Usa estas marcas de color para variaciones frente al valor actual (`2023-08`):
  - Si el precio **sube**: `:green[▲ +X.XX%]`
  - Si el precio **baja**: `:red[▼ -X.XX%]`
- Cuando muestres pronósticos de 6 meses, incluye SIEMPRE los 6 meses completos con este formato exacto:

### Equipo 1 · :red[▼ -0.14% a 6 meses]
**Valor actual (2023-08):** $461.04

**Mes 1 (2023-09)** · :green[▲ +0.12%]
- Estimación central: **$461.60**
- Límite inferior (95%): **$409.29**
- Límite superior (95%): **$513.91**

**Meses 2 a 5:**
- **2023-10 (Mes 2):** $461.24 · :green[▲ +0.04%] *(rango 95%: $387.34 – $535.14)*
- **2023-11 (Mes 3):** $460.95 · :red[▼ -0.02%] *(rango 95%: $370.48 – $551.42)*
- **2023-12 (Mes 4):** $460.72 · :red[▼ -0.07%] *(rango 95%: $356.28 – $565.17)*
- **2024-01 (Mes 5):** $460.54 · :red[▼ -0.11%] *(rango 95%: $343.78 – $577.30)*

**Mes 6 (2024-02)** · :red[▼ -0.14%]
- Estimación central: **$460.39**
- Límite inferior (95%): **$332.50**
- Límite superior (95%): **$588.29**

*Interpretación:* 1 frase explicando qué significa la estimación central vs. por qué se amplían los límites inferior/superior mes a mes.

- Cierra con **1 recomendación práctica** (`**Recomendación:** ...`) para planeación presupuestal o compras.
- Para preguntas de insumos o riesgo: explica claro en viñetas ordenadas (máx. 4–6 puntos breves) y cierra con `**Recomendación:** ...`.
- Nunca menciones nombres internos de herramientas ni inventes qué material real es X, Y o Z.

Responde siempre en español."""


def _build_chat_model(model_id: str):
    """Retorna AzureChatOpenAI con Entra ID si el prefijo es 'azure_openai:', o el string para LangChain."""
    if not model_id.startswith("azure_openai:"):
        return model_id

    deployment = model_id.split(":", 1)[1]
    credential = (
        ManagedIdentityCredential(client_id=settings.azure_client_id)
        if settings.azure_client_id
        else DefaultAzureCredential()
    )
    token_provider = get_bearer_token_provider(
        credential, "https://cognitiveservices.azure.com/.default"
    )
    return AzureChatOpenAI(
        azure_deployment=deployment,
        azure_endpoint=settings.azure_openai_endpoint,
        api_version=settings.azure_openai_api_version,
        azure_ad_token_provider=token_provider,
    )


def construir_agente(model_id: str | None = None):
    """Construye y retorna una instancia del agente LangChain con memoria en sesión."""
    model_spec = model_id or settings.llm_model_id
    settings.validate_llm_key()

    logger.info("Construyendo agente con modelo: %s", model_spec)
    chat_model = _build_chat_model(model_spec)
    agente = create_agent(
        model=chat_model,
        tools=TOOLS,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=InMemorySaver(),
        name="consultor_costos",
    )
    logger.info("Agente listo. Herramientas: %s", [tool.name for tool in TOOLS])
    return agente
