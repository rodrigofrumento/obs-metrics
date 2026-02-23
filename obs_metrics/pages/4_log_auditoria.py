import streamlit as st
from obs_metrics.db.repositories import list_audit

st.title("Log / Auditoria")
st.caption("Eventos do sistema: config, sync, erros, execuções e auditoria operacional.")

rows = list_audit(limit=300)

if not rows:
    st.info("Sem logs ainda.")
else:
    st.dataframe(rows, use_container_width=True)