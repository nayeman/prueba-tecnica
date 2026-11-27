"""
src/agent — Paquete del Agente de IA
======================================
API pública del módulo del agente conversacional.

Uso:
    from src.agent import construir_agente
    agente = construir_agente()

Levantar UI:
    uv run python -m uvicorn src.agent.app:app --port 8501
"""

from src.agent.agent import construir_agente

__all__ = ["construir_agente"]
