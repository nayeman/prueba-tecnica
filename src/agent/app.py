"""
app.py — Interfaz Streamlit del Agente de Costos
================================================
UI minimalista estilo ChatGPT enfocada en texto claro y ordenado para el negocio.

Ejecutar:
    uv run streamlit run src/agent/app.py
"""

import os
import sys
import uuid
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.agent.agent import construir_agente
from src.config import get_logger, settings

logger = get_logger(__name__)

QUICK_PROMPTS = [
    ("Pronóstico 6 meses", "¿Cuál es el costo estimado del Equipo 1 y Equipo 2 para los próximos 6 meses?"),
    ("¿Qué insumos explican?", "¿Qué materias primas explican el costo de cada equipo y cuál es ruido?"),
    ("Riesgo presupuestal", "¿Cómo usamos los rangos de incertidumbre para planear compras y presupuesto?"),
    ("Noticias de insumos", "¿Qué información externa tenemos sobre el mercado de las materias primas X, Y o Z?"),
]

CUSTOM_CSS = """
<style>
.block-container {
    padding-top: 2.2rem;
    max-width: 780px;
}
div[data-testid="stBottom"] > div {
    max-width: 780px;
    margin: 0 auto;
    padding-bottom: 0.45rem;
}
div[data-testid="stBottom"] .stButton > button {
    border-radius: 10px;
    border: 1px solid rgba(128, 128, 128, 0.30);
    background: transparent;
    font-size: 0.82rem;
    padding: 0.32rem 0.72rem;
    min-height: 0;
    line-height: 1.3;
    white-space: nowrap;
}
div[data-testid="stBottom"] .stButton > button:hover {
    border-color: rgba(128, 128, 128, 0.65);
    background: rgba(128, 128, 128, 0.10);
}
.chat-disclaimer {
    text-align: center;
    font-size: 0.74rem;
    opacity: 0.62;
    margin: 0.35rem 0 0 0;
}
</style>
"""

st.set_page_config(
    page_title="Consultor de Costos — Prueba Técnica",
    page_icon="🏗️",
    layout="centered",
)
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def init_session_state() -> None:
    """Inicializa el estado conversacional de la sesión."""
    if "thread_id" not in st.session_state:
        st.session_state.thread_id = str(uuid.uuid4())
    if "agente" not in st.session_state:
        st.session_state.agente = None
    if "mensajes" not in st.session_state:
        st.session_state.mensajes = []
    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = None


def render_sidebar() -> str:
    """Renderiza una barra lateral minimalista enfocada solo en la API key."""
    env_key = settings.google_api_key.strip()

    with st.sidebar:
        st.markdown("### ⚙️ Configuración")
        if env_key:
            st.success("API Key cargada desde `.env`", icon="✅")
            with st.expander("Cambiar API Key"):
                custom_key = st.text_input(
                    "Google AI API Key",
                    type="password",
                    placeholder="AIza...",
                    help="Opcional: reemplaza temporalmente la clave del .env",
                )
            active_key = custom_key.strip() or env_key
        else:
            st.info("No se detectó `GOOGLE_API_KEY` en `.env`.")
            active_key = st.text_input(
                "Google AI API Key",
                type="password",
                placeholder="AIza...",
                help="Obtenla gratis en aistudio.google.com",
            ).strip()

        if active_key:
            os.environ["GOOGLE_API_KEY"] = active_key
            settings.google_api_key = active_key

        if st.session_state.mensajes:
            st.divider()
            if st.button("🗑️ Nueva conversación", width="stretch"):
                st.session_state.mensajes = []
                st.session_state.thread_id = str(uuid.uuid4())
                st.rerun()

    return active_key


def extract_text(content: str | list) -> str:
    """Normaliza la salida del LLM ya sea string plano o lista de bloques."""
    if isinstance(content, str):
        return content
    parts = [
        item.get("text", "") if isinstance(item, dict) else str(item)
        for item in content
    ]
    return "\n".join(part for part in parts if part)


def run_agent_turn(prompt: str) -> None:
    """Envía una pregunta al agente, muestra el intercambio y guarda el historial."""
    st.session_state.mensajes.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Analizando..."):
            try:
                config = {"configurable": {"thread_id": st.session_state.thread_id}}
                result = st.session_state.agente.invoke(
                    {"messages": [{"role": "user", "content": prompt}]},
                    config=config,
                )
                response = extract_text(result["messages"][-1].content)
            except Exception as exc:
                logger.error("Error en invocación del agente: %s", exc)
                response = f"⚠️ No se pudo procesar la consulta: {exc}"
        st.markdown(response)

    st.session_state.mensajes.append({"role": "assistant", "content": response})


init_session_state()
api_key = render_sidebar()

st.title("🏗️ Consultor de Costos Operativos")
st.caption("Planeación financiera y estimación de costos de Equipo 1 y Equipo 2 según materias primas (X, Y, Z).")

if not api_key:
    st.warning("👈 Agrega tu Google AI API Key en la barra lateral para activar el chat.")
    st.stop()

if st.session_state.agente is None:
    with st.spinner("Inicializando agente..."):
        try:
            st.session_state.agente = construir_agente()
        except Exception as exc:
            logger.error("Error al inicializar agente: %s", exc)
            st.error(f"Error al inicializar el agente: {exc}")
            st.stop()

for msg in st.session_state.mensajes:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

with st.bottom:
    if not st.session_state.mensajes:
        with st.container(horizontal=True, gap="small"):
            for idx, (label, full_question) in enumerate(QUICK_PROMPTS):
                if st.button(label, key=f"chip_{idx}"):
                    st.session_state.pending_prompt = full_question
                    st.rerun()

    typed_prompt = st.chat_input("Ej. ¿Cuánto costará el Equipo 1 los próximos 6 meses?")
    st.markdown(
        '<p class="chat-disclaimer">'
        "El agente de IA puede cometer errores. Verifica los resultados y cifras en los reportes oficiales antes de tomar decisiones."
        "</p>",
        unsafe_allow_html=True,
    )

queued_prompt = st.session_state.pending_prompt
st.session_state.pending_prompt = None
active_prompt = queued_prompt or typed_prompt

if active_prompt:
    run_agent_turn(active_prompt)
