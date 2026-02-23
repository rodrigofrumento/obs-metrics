from obs_metrics.db.repositories import add_audit

def audit_info(source: str, message: str, context: dict | None = None) -> None:
    add_audit("INFO", source, message, context)

def audit_error(source: str, message: str, context: dict | None = None) -> None:
    add_audit("ERROR", source, message, context)