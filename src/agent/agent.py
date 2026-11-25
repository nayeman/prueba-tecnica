"""
agent.py — Agente de IA con LangChain
======================================
Entregable 3.3 — Caso Consultoría: Gestión de Costos Operativos

Construye y expone un agente conversacional usando create_agent de LangChain.
El agente usa herramientas (tools.py) para responder preguntas sobre:
  - Pronóstico de costos de equipos
  - Hallazgos del análisis EDA / Regresión OLS
  - Noticias del mercado de materias primas

Uso:
    from src.agent.agent import construir_agente
    agente = construir_agente()
    respuesta = agente.invoke({"messages": [{"role": "user", "content": "¿Qué materia prima debo vigilar?"}]})
"""

from langgraph.checkpoint.memory import InMemorySaver
from langchain.agents import create_agent

from src.config import get_logger, settings
from src.agent.tools import TOOLS

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# PROMPT DEL SISTEMA
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """Eres un asistente consultor de datos especializado en gestión de costos operativos para proyectos de construcción.

Tu rol:
- Responder preguntas sobre los costos históricos y proyectados de Equipo 1 y Equipo 2.
- Explicar qué materias primas (X, Y, Z) determinan el precio de cada equipo y por qué.
- Buscar contexto de mercado cuando el usuario lo solicite.
- Ser claro, directo y basado en datos.

Tienes acceso a estas herramientas:
1. consultar_forecast       → tabla de pronóstico de costos por mes
2. consultar_hallazgos_eda  → resultados de la regresión OLS (ecuaciones, R², variables)
3. buscar_noticias_mercado  → noticias actuales de precios de insumos industriales

Cuando el usuario pregunta por costos futuros → usa consultar_forecast.
Cuando pregunta por relaciones entre materias primas y equipos → usa consultar_hallazgos_eda.
Cuando pide contexto externo, noticias o tendencias de mercado → usa buscar_noticias_mercado.

Responde siempre en español. Sé conciso y cita los datos numéricos cuando los tengas.
"""


# ---------------------------------------------------------------------------
# FACTORY: construir el agente
# ---------------------------------------------------------------------------
def construir_agente(model_id: str | None = None):
    """
    Construye y retorna un agente LangChain con memoria en sesión.

    Args:
        model_id: identificador del modelo en formato 'proveedor:modelo'.
                  Si es None, usa LLM_MODEL_ID del .env (default: gemini-2.5-flash).

    Returns:
        Instancia del agente lista para invocar.
    """
    model = model_id or settings.llm_model_id
    settings.validate_llm_key()

    logger.info("Construyendo agente con modelo: %s", model)

    agente = create_agent(
        model=model,
        tools=TOOLS,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=InMemorySaver(),
        name="consultor_costos",
    )

    logger.info("Agente listo. Herramientas: %s", [t.name for t in TOOLS])
    return agente


# ---------------------------------------------------------------------------
# Verificación rápida en terminal
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uuid

    agente = construir_agente()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    preguntas = [
        "¿Qué materia prima determina más el precio del Equipo 1?",
        "¿Cuánto se espera que cueste el Equipo 2 el próximo mes?",
    ]

    for pregunta in preguntas:
        print(f"\n👤 Usuario: {pregunta}")
        resultado = agente.invoke(
            {"messages": [{"role": "user", "content": pregunta}]},
            config=config,
        )
        respuesta = resultado["messages"][-1].content
        print(f"🤖 Agente: {respuesta}")
