"""
app.py — UI web mínima del Agente de Costos (Starlette + HTML)
==============================================================
Sin Streamlit: solo un endpoint de chat y una página estática.
Ejecutar en local:
    uv run python -m uvicorn src.agent.app:app --reload --port 8501
"""

import threading
from pathlib import Path
from uuid import uuid4

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from src.agent.agent import construir_agente
from src.config import get_logger, settings

logger = get_logger(__name__)
UI_DIR = Path(__file__).resolve().parent.parent / "ui"

_agente = None
_agente_lock = threading.Lock()


def _get_agente():
    """Construye el agente una sola vez, en el primer mensaje."""
    global _agente
    if _agente is None:
        with _agente_lock:
            if _agente is None:
                _agente = construir_agente()
    return _agente


async def index(request):
    """Entrega la página del chat."""
    return FileResponse(UI_DIR / "index.html")


async def health(request):
    """Health check para Container Apps."""
    return JSONResponse({"status": "ok"})


async def config(request):
    """Expone el proveedor y modelo activos para mostrarlos en la UI."""
    provider, _, deployment = settings.llm_model_id.partition(":")
    return JSONResponse(
        {
            "provider": provider,
            "deployment": deployment or provider,
            "managed_identity": provider == "azure_openai",
        }
    )


async def chat(request):
    """Recibe una pregunta, invoca al agente y devuelve la respuesta."""
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "JSON inválido."}, status_code=400)

    message = str(payload.get("message", "")).strip()
    thread_id = str(payload.get("thread_id", "")).strip() or str(uuid4())
    if not message:
        return JSONResponse({"error": "El mensaje está vacío."}, status_code=400)

    try:
        result = await run_in_threadpool(
            lambda: _get_agente().invoke(
                {"messages": [{"role": "user", "content": message}]},
                config={"configurable": {"thread_id": thread_id}},
            )
        )
    except Exception as exc:
        logger.exception("Error al invocar el agente")
        return JSONResponse({"error": str(exc)}, status_code=500)

    content = result["messages"][-1].content
    if isinstance(content, list):
        content = "\n".join(
            item.get("text", "") if isinstance(item, dict) else str(item)
            for item in content
        )
    return JSONResponse({"response": content, "thread_id": thread_id})


app = Starlette(
    routes=[
        Route("/", index),
        Route("/health", health),
        Route("/config", config),
        Route("/chat", chat, methods=["POST"]),
        Mount("/ui", app=StaticFiles(directory=UI_DIR), name="ui"),
    ]
)
