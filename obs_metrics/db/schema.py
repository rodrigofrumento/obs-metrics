SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;

CREATE TABLE IF NOT EXISTS app_settings (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  jira_base_url TEXT,
  jira_email TEXT,
  jira_api_token_enc TEXT,
  selected_projects TEXT, -- JSON array string
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  event_type TEXT NOT NULL,
  event_source TEXT NOT NULL,
  message TEXT NOT NULL,
  context_json TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS jira_sync_state (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  scope_key TEXT NOT NULL, -- ex: "projects:ABC,DEF"
  last_sync_iso TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  UNIQUE(scope_key)
);

CREATE TABLE IF NOT EXISTS jira_issues (
  issue_key TEXT PRIMARY KEY,
  issue_id TEXT,
  project_key TEXT,
  issue_type TEXT,
  summary TEXT,
  status TEXT,
  created_at TEXT,
  updated_at TEXT,
  assignee TEXT,
  labels_json TEXT,
  raw_json TEXT
);

CREATE TABLE IF NOT EXISTS jira_transitions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  issue_key TEXT NOT NULL,
  from_status TEXT,
  to_status TEXT NOT NULL,
  changed_at TEXT NOT NULL,
  author TEXT,
  raw_json TEXT,
  UNIQUE(issue_key, to_status, changed_at)
);

CREATE INDEX IF NOT EXISTS idx_transitions_issue_key ON jira_transitions(issue_key);
CREATE INDEX IF NOT EXISTS idx_transitions_changed_at ON jira_transitions(changed_at);
"""