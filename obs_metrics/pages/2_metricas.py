import streamlit as st
from obs_metrics.services.jira_sync_service import run_sync
from obs_metrics.services.audit_service import audit_error
from obs_metrics.db.repositories import load_settings
from obs_metrics.services.kpi_service import generate_kpis
import json


st.title("Métricas")
st.caption("Painel geral: previsibilidade, filas, retrabalho e bloqueios (MVP).")

col1, col2 = st.columns([1, 2])

with col1:
    if st.button("Sincronizar Jira agora", type="primary"):
        try:
            res = run_sync()
            st.success(f"Sync OK: {res['issues']} issues, {res['transitions_inserted']} transições.")
        except Exception as e:
            audit_error("ui", "Erro ao rodar sync", {"error": str(e)})
            st.error(f"Erro no sync: {e}")

    st.divider()
    st.subheader("KPIs Executivos")

    settings = load_settings()
    projects = []
    try:
        projects = json.loads(settings.get("selected_projects") or "[]")
    except Exception:
        projects = []

    kpis = generate_kpis(period_days=14, project_keys=projects if projects else None)

    cols = st.columns(3)
    for i, k in enumerate(kpis):
        col = cols[i % 3]
        delta_txt = ""
        if k.delta is not None:
            sign = "+" if k.delta > 0 else ""
            delta_txt = f"{sign}{k.delta} {k.delta_unit}"

        col.metric(
            label=k.title,
            value=f"{k.value} {k.unit}",
            delta=delta_txt if delta_txt else None,
        )
        if k.note:
            col.caption(k.note)

with col2:
    st.info("Depois do sync, vamos calcular Lead/Cycle (P50/P85/P95) e exibir aqui.")