"""
app.py — Interfaz Streamlit del Agente de IA
=============================================
Entregable 3.3 — Caso Consultoría: Gestión de Costos Operativos

Levanta una UI de chat donde el evaluador puede preguntarle al agente
sobre los hallazgos del análisis, el forecast de costos y el contexto
de mercado de las materias primas.

Ejecutar:
    streamlit run src/agent/app.py

Requiere la variable de entorno:
    GOOGLE_API_KEY=<tu_api_key_de_gemini>   (gratuita en aistudio.google.com)
  o bien:
    OPENAI_API_KEY=<tu_key>  → cambiar MODEL_ID abajo a 'openai:gpt-4o-mini'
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

# ---------------------------------------------------------------------------
# CONFIGURACIÓN DE STREAMLIT
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Consultor de Costos — DataKnow",
    page_icon="🏗️",
    layout="centered",
)

# ---------------------------------------------------------------------------
# SIDEBAR — API key y contexto del agente
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("⚙️ Configuración")

    # Si ya viene del .env no pide la key en la UI
    api_key = st.text_input(
        "Google AI API Key",
        type="password",
        help="Obtenla gratis en aistudio.google.com — o ponla en .env",
        value=settings.google_api_key,
    )
    if api_key:
        os.environ["GOOGLE_API_KEY"] = api_key
        settings.google_api_key = api_key

    st.divider()
    st.markdown("### 🔬 Hallazgos del análisis")
    st.markdown("""
**Equipo 1**
- Depende **80% de Materia Prima Y** y 20% de X
- Materia Prima Z → ruido (p = 0.9989)
- R² = **0.9947** | RMSE = **8.27**

**Equipo 2**
- X, Y y Z aportan **~33% cada una**
- R² = **0.9915** | RMSE = **15.67**
""")
    st.divider()
    st.markdown("### 💬 Preguntas de ejemplo")
    ejemplos = [
        "¿Cuánto costará el Equipo 1 el próximo mes?",
        "¿Qué materia prima debo vigilar más?",
        "¿Hay noticias sobre el precio del acero?",
        "¿Por qué el Equipo 2 depende de tres insumos?",
        "Dame el pronóstico completo del Equipo 2",
    ]
    for ej in ejemplos:
        st.markdown(f"- *{ej}*")


# ---------------------------------------------------------------------------
# ESTADO DE SESIÓN
# ---------------------------------------------------------------------------
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

if "agente" not in st.session_state:
    st.session_state.agente = None

if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

# ---------------------------------------------------------------------------
# INICIALIZAR AGENTE
# ---------------------------------------------------------------------------
if api_key and st.session_state.agente is None:
    with st.spinner("Inicializando agente..."):
        try:
            st.session_state.agente = construir_agente()
            logger.info("Agente inicializado desde Streamlit")
        except Exception as e:
            logger.error("Error al inicializar agente: %s", e)
            st.error(f"Error al inicializar el agente: {e}")

# ---------------------------------------------------------------------------
# TÍTULO Y DESCRIPCIÓN
# ---------------------------------------------------------------------------
st.title("🏗️ Consultor de Costos Operativos")
st.caption("Agente de IA para análisis de costos de equipos en proyectos de construcción")

if not api_key:
    st.warning("👈 Ingresa tu Google AI API Key en el panel lateral para activar el agente.")
    st.stop()

# ---------------------------------------------------------------------------
# HISTORIAL DE CHAT
# ---------------------------------------------------------------------------
for msg in st.session_state.mensajes:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ---------------------------------------------------------------------------
# INPUT DEL USUARIO
# ---------------------------------------------------------------------------
if prompt := st.chat_input("Escribe tu pregunta sobre los costos o las materias primas..."):
    # Mostrar mensaje del usuario
    st.session_state.mensajes.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Invocar el agente
    with st.chat_message("assistant"):
        with st.spinner("Analizando..."):
            try:
                config = {"configurable": {"thread_id": st.session_state.thread_id}}
                resultado = st.session_state.agente.invoke(
                    {"messages": [{"role": "user", "content": prompt}]},
                    config=config,
                )
                respuesta = resultado["messages"][-1].content
            except Exception as e:
                respuesta = f"⚠️ Error: {e}"

        st.markdown(respuesta)

    st.session_state.mensajes.append({"role": "assistant", "content": respuesta})
