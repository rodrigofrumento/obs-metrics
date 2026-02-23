import os
import streamlit as st

from obs_metrics.db.repositories import load_settings, save_settings
from obs_metrics.security.crypto import encrypt
from obs_metrics.services.audit_service import audit_info, audit_error

st.title("Configurações")

current = load_settings() or {}
default_base_url = current.get("jira_base_url") or os.getenv("JIRA_BASE_URL", "")
default_email = current.get("jira_email") or ""
default_projects = current.get("selected_projects") or "[]"

st.subheader("Jira Cloud")

jira_base_url = st.text_input("Jira Base URL", value=default_base_url, placeholder="https://xxx.atlassian.net")
jira_email = st.text_input("Jira Email", value=default_email, placeholder="voce@empresa.com")
jira_token = st.text_input("Jira API Token", value="", type="password", help="Será salvo criptografado no SQLite.")

st.subheader("Projetos")
projects_raw = st.text_area(
    "Project Keys (um por linha)",
    value="",
    placeholder="ABC\nDEF\nMOB",
    help="Você pode começar com 1 projeto para validar o pipeline.",
)

if st.button("Salvar configurações", type="primary"):
    try:
        projects = [p.strip() for p in projects_raw.splitlines() if p.strip()]
        token_enc = current.get("jira_api_token_enc") or ""

        # só sobrescreve token se usuário digitou um novo
        if jira_token.strip():
            token_enc = encrypt(jira_token.strip())

        save_settings(
            jira_base_url=jira_base_url.strip(),
            jira_email=jira_email.strip(),
            jira_api_token_enc=token_enc,
            selected_projects=projects,
        )
        audit_info("config", "Configurações salvas", {"projects": projects})
        st.success("Configurações salvas.")
    except Exception as e:
        audit_error("config", "Falha ao salvar configurações", {"error": str(e)})
        st.error(f"Erro ao salvar: {e}")