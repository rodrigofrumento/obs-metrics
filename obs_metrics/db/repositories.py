import json
from datetime import datetime, timezone
from typing import Any, Optional

from obs_metrics.db.connection import connect
from obs_metrics.db.schema import SCHEMA_SQL

def init_db() -> None:
    conn = connect()
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    conn.close()

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def save_settings(
    jira_base_url: str,
    jira_email: str,
    jira_api_token_enc: str,
    selected_projects: list[str],
) -> None:
    conn = connect()
    conn.execute("""
      INSERT INTO app_settings(id, jira_base_url, jira_email, jira_api_token_enc, selected_projects, updated_at)
      VALUES (1, ?, ?, ?, ?, ?)
      ON CONFLICT(id) DO UPDATE SET
        jira_base_url=excluded.jira_base_url,
        jira_email=excluded.jira_email,
        jira_api_token_enc=excluded.jira_api_token_enc,
        selected_projects=excluded.selected_projects,
        updated_at=excluded.updated_at
    """, (jira_base_url, jira_email, jira_api_token_enc, json.dumps(selected_projects), now_iso()))
    conn.commit()
    conn.close()

def load_settings() -> Optional[dict[str, Any]]:
    conn = connect()
    row = conn.execute("SELECT * FROM app_settings WHERE id=1").fetchone()
    conn.close()
    if not row:
        return None
    return dict(row)

def add_audit(event_type: str, event_source: str, message: str, context: dict | None = None) -> None:
    import json
    conn = connect()
    conn.execute("""
      INSERT INTO audit_log(event_type, event_source, message, context_json, created_at)
      VALUES (?, ?, ?, ?, ?)
    """, (event_type, event_source, message, json.dumps(context or {}), now_iso()))
    conn.commit()
    conn.close()

def list_audit(limit: int = 200) -> list[dict]:
    conn = connect()
    rows = conn.execute("""
      SELECT id, event_type, event_source, message, context_json, created_at
      FROM audit_log
      ORDER BY id DESC
      LIMIT ?
    """, (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_sync_state(scope_key: str) -> Optional[str]:
    conn = connect()
    row = conn.execute(
        "SELECT last_sync_iso FROM jira_sync_state WHERE scope_key=?",
        (scope_key,),
    ).fetchone()
    conn.close()
    return row["last_sync_iso"] if row else None

def set_sync_state(scope_key: str, last_sync_iso: str) -> None:
    conn = connect()
    conn.execute("""
      INSERT INTO jira_sync_state(scope_key, last_sync_iso, created_at, updated_at)
      VALUES (?, ?, ?, ?)
      ON CONFLICT(scope_key) DO UPDATE SET
        last_sync_iso=excluded.last_sync_iso,
        updated_at=excluded.updated_at
    """, (scope_key, last_sync_iso, now_iso(), now_iso()))
    conn.commit()
    conn.close()

def upsert_issue(issue: dict) -> None:
    conn = connect()
    conn.execute("""
      INSERT INTO jira_issues(
        issue_key, issue_id, project_key, issue_type, summary, status,
        created_at, updated_at, assignee, labels_json, raw_json
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
      ON CONFLICT(issue_key) DO UPDATE SET
        issue_id=excluded.issue_id,
        project_key=excluded.project_key,
        issue_type=excluded.issue_type,
        summary=excluded.summary,
        status=excluded.status,
        created_at=excluded.created_at,
        updated_at=excluded.updated_at,
        assignee=excluded.assignee,
        labels_json=excluded.labels_json,
        raw_json=excluded.raw_json
    """, (
        issue["issue_key"],
        issue.get("issue_id"),
        issue.get("project_key"),
        issue.get("issue_type"),
        issue.get("summary"),
        issue.get("status"),
        issue.get("created_at"),
        issue.get("updated_at"),
        issue.get("assignee"),
        json.dumps(issue.get("labels", []), ensure_ascii=False),
        json.dumps(issue.get("raw", {}), ensure_ascii=False),
    ))
    conn.commit()
    conn.close()

def insert_transitions(issue_key: str, transitions: list[dict]) -> int:
    conn = connect()
    inserted = 0
    for t in transitions:
        cur = conn.execute("""
          INSERT OR IGNORE INTO jira_transitions(
            issue_key, from_status, to_status, changed_at, author, raw_json
          ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            issue_key,
            t.get("from_status"),
            t.get("to_status"),
            t["changed_at"],
            t.get("author"),
            json.dumps(t.get("raw", {}), ensure_ascii=False),
        ))
        if cur.rowcount == 1:
            inserted += 1
    conn.commit()
    conn.close()
    return inserted