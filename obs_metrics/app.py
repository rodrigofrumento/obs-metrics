import streamlit as st
from obs_metrics.db.repositories import init_db

st.set_page_config(
    page_title="obs-metrics",
    page_icon="📈",
    layout="wide",
)

init_db()

st.title("obs-metrics")
st.caption("Métricas de fluxo (Jira) com governança, previsibilidade e auditoria.")

st.info("Use o menu lateral para configurar e navegar entre as páginas.")