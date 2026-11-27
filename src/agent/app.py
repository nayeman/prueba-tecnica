"""
app.py — Interfaz Streamlit del Agente de IA
=============================================
UI minimalista estilo ChatGPT para consultar hallazgos, backtesting y pronóstico a 6 meses.

Ejecutar:
    uv run streamlit run src/agent/app.py
"""

import os
import sys
import uuid
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.agent.agent import construir_agente
from src.config import FORECAST_PATH, get_logger, settings

logger = get_logger(__name__)

QUICK_PROMPTS = [
    ("Pronóstico 6 meses", "¿Cuál es el costo estimado del Equipo 1 y Equipo 2 para los próximos 6 meses?"),
    ("¿Qué insumos explican?", "¿Qué materias primas explican el precio de cada equipo y cuál se descartó?"),
    ("¿Hay sobreajuste?", "¿Cómo validaron que el modelo no tiene sobreajuste?"),
    ("IA vs. Agente", "¿Cuál es la diferencia entre el modelo predictivo y este Agente de IA?"),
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
.forecast-kpi {
    margin: 0.35rem 0 0.5rem 0;
}
.forecast-kpi-value {
    font-size: 1.55rem;
    font-weight: 700;
    color: #34d399;
    line-height: 1.2;
}
.forecast-kpi-label {
    font-size: 0.82rem;
    opacity: 0.75;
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


def render_forecast_visual(equipos: list[str], key_prefix: str) -> None:
    """Muestra KPI de Mes 1 y gráfico de 3 líneas (Límite inferior, Estimación, Superior)."""
    if not FORECAST_PATH.exists() or not equipos:
        return

    forecast_df = pd.read_csv(FORECAST_PATH)
    month_labels = [f"Mes {i + 1}" for i in range(len(forecast_df))]

    kpi_cols = st.columns(len(equipos))
    for col_box, eq in zip(kpi_cols, equipos):
        first_val = forecast_df[f"{eq}_mean"].iloc[0]
        label = eq.replace("Equipo", "Equipo ")
        col_box.markdown(
            f'<div class="forecast-kpi">'
            f'<div class="forecast-kpi-value">${first_val:,.2f}</div>'
            f'<div class="forecast-kpi-label">Costo estimado {label} · Mes 1 ({forecast_df["Date"].iloc[0][:7]})</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

    fig = make_subplots(
        rows=1,
        cols=len(equipos),
        subplot_titles=[eq.replace("Equipo", "Equipo ") for eq in equipos],
    )
    series_style = [
        ("lower_95", "Límite inferior (95%)", "#f5b041"),
        ("mean", "Estimación", "#6366f1"),
        ("upper_95", "Límite superior (95%)", "#ec4899"),
    ]

    for col_idx, eq in enumerate(equipos, start=1):
        for suffix, name, color in series_style:
            fig.add_trace(
                go.Scatter(
                    x=month_labels,
                    y=forecast_df[f"{eq}_{suffix}"],
                    mode="lines+markers",
                    name=name,
                    line=dict(color=color, width=2.2),
                    marker=dict(size=6),
                    showlegend=(col_idx == 1),
                ),
                row=1,
                col=col_idx,
            )

    fig.update_layout(
        height=300,
        margin=dict(l=16, r=16, t=36, b=40),
        legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="center", x=0.5),
        template="plotly_dark",
    )
    st.plotly_chart(fig, width="stretch", key=f"forecast_chart_{key_prefix}")


def detect_queried_equipments(messages: list, base_count: int) -> list[str]:
    """Detecta qué equipos consultó el agente en las llamadas a herramientas de este turno."""
    found: list[str] = []
    for msg in messages[base_count:]:
        if getattr(msg, "name", None) == "consultar_forecast":
            content = str(getattr(msg, "content", ""))
            for eq in ("Equipo1", "Equipo2"):
                if eq in content and eq not in found:
                    found.append(eq)
    return found


def run_agent_turn(prompt: str) -> None:
    """Envía una pregunta al agente, muestra el intercambio y guarda el historial."""
    st.session_state.mensajes.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    equipos_chart: list[str] = []
    with st.chat_message("assistant"):
        with st.spinner("Consultando modelos y hallazgos..."):
            try:
                config = {"configurable": {"thread_id": st.session_state.thread_id}}
                prev_state = st.session_state.agente.get_state(config)
                base_count = len(prev_state.values.get("messages", [])) if prev_state and prev_state.values else 0

                result = st.session_state.agente.invoke(
                    {"messages": [{"role": "user", "content": prompt}]},
                    config=config,
                )
                response = extract_text(result["messages"][-1].content)
                equipos_chart = detect_queried_equipments(result["messages"], base_count)
            except Exception as exc:
                logger.error("Error en invocación del agente: %s", exc)
                response = f"⚠️ No se pudo procesar la consulta: {exc}"

        st.markdown(response)
        render_forecast_visual(equipos_chart, key_prefix=f"live_{len(st.session_state.mensajes)}")

    st.session_state.mensajes.append({"role": "assistant", "content": response, "equipos_chart": equipos_chart})


init_session_state()
api_key = render_sidebar()

st.title("🏗️ Consultor de Costos Operativos")
st.caption("Pregunta sobre insumos (`X, Y, Z`), métricas de validación o pronósticos a 6 meses.")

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

for msg_idx, msg in enumerate(st.session_state.mensajes):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("equipos_chart"):
            render_forecast_visual(msg["equipos_chart"], key_prefix=f"hist_{msg_idx}")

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
