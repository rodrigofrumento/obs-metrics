from datetime import datetime, timezone, timedelta
from obs_metrics.db.repositories import (
    load_settings, get_sync_state, set_sync_state,
    upsert_issue, insert_transitions
)
from obs_metrics.security.crypto import decrypt
from obs_metrics.services.audit_service import audit_info, audit_error
from obs_metrics.integrations.jira_client import JiraClient

def _scope_key(projects: list[str]) -> str:
    return "projects:" + ",".join(projects)

def _jql(projects: list[str], last_sync_iso: str | None) -> str:
    projects_clause = ",".join([f'"{p}"' for p in projects])
    base = f'project in ({projects_clause})'
    if last_sync_iso:
        # janela de segurança: volta 6h
        base += ' AND updated >= -6h'
    else:
        base += ' AND updated >= -30d'
    return base + " ORDER BY updated ASC"

def _extract_transitions(issue_json: dict) -> list[dict]:
    histories = issue_json.get("changelog", {}).get("histories", [])
    out: list[dict] = []
    for h in histories:
        changed_at = h.get("created")
        author = (h.get("author") or {}).get("displayName")
        for item in h.get("items", []):
            if item.get("field") == "status":
                out.append({
                    "from_status": item.get("fromString"),
                    "to_status": item.get("toString"),
                    "changed_at": changed_at,
                    "author": author,
                    "raw": item,
                })
    return out

def run_sync() -> dict:
    settings = load_settings()
    if not settings:
        raise RuntimeError("Configurações não encontradas. Preencha a página Configurações.")

    base_url = settings.get("jira_base_url")
    email = settings.get("jira_email")
    token_enc = settings.get("jira_api_token_enc")
    projects = []
    try:
        import json
        projects = json.loads(settings.get("selected_projects") or "[]")
    except Exception:
        projects = []

    if not base_url or not email or not token_enc or not projects:
        raise RuntimeError("Config incompleta: base_url, email, token e projetos são obrigatórios.")

    token = decrypt(token_enc)
    client = JiraClient(base_url, email, token)

    scope = _scope_key(projects)
    last_sync = get_sync_state(scope)

    jql = _jql(projects, last_sync)
    audit_info("jira_sync", "Iniciando sync Jira", {"scope": scope, "jql": jql})

    keys: list[str] = []

    fields = ["summary", "issuetype", "status", "created", "updated", "assignee", "labels", "project"]

    next_token = None
    keys: list[str] = []

    while True:
        data = client.search_issues_jql(
            jql=jql,
            next_page_token=next_token,
            max_results=100,
            fields=fields,
        )

        issues = data.get("issues", []) or []
        keys.extend([i["key"] for i in issues])

        if data.get("isLast") is True:
            break

        next_token = data.get("nextPageToken")
        if not next_token:
            # proteção: se a API não retornar token e não marcar isLast, não entra em loop infinito
            break

    issues_upserted = 0
    transitions_inserted = 0

    for k in keys:
        try:
            issue = client.get_issue_with_changelog(k)
            f = issue.get("fields", {})
            issue_obj = {
                "issue_key": issue["key"],
                "issue_id": issue.get("id"),
                "project_key": (f.get("project") or {}).get("key"),
                "issue_type": (f.get("issuetype") or {}).get("name"),
                "summary": f.get("summary"),
                "status": (f.get("status") or {}).get("name"),
                "created_at": f.get("created"),
                "updated_at": f.get("updated"),
                "assignee": (f.get("assignee") or {}).get("displayName"),
                "labels": f.get("labels") or [],
                "raw": issue,
            }
            upsert_issue(issue_obj)
            issues_upserted += 1

            trs = _extract_transitions(issue)
            transitions_inserted += insert_transitions(issue["key"], trs)

        except Exception as e:
            audit_error("jira_sync", "Falha ao sincronizar issue", {"issue": k, "error": str(e)})

    set_sync_state(scope, datetime.now(timezone.utc).isoformat())
    audit_info("jira_sync", "Sync Jira finalizado", {
        "issues": issues_upserted,
        "transitions_inserted": transitions_inserted,
        "scope": scope
    })

    return {"issues": issues_upserted, "transitions_inserted": transitions_inserted, "scope": scope}