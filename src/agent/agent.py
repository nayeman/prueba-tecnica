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
from src.agent.prompt import SYSTEM_PROMPT


logger = get_logger(__name__)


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
