from sqlalchemy import inspect

from .models import AuditLog

BUSINESS = ("project", "requirement", "test_case", "execution", "bug", "bug_evidence",
            "test_suite", "test_suite_case", "test_run", "test_run_case", "bug_comment", "environment")
# Only field names and explicitly enumerated non-sensitive values enter the log.
TRACK_VALUES = {"role", "is_active", "review_status", "status", "result",
                "priority", "severity", "source", "requirement_id",
                "test_case_id", "execution_id", "user_id"}


def changes_for(row):
    changes = {}
    state = inspect(row)
    for column in state.mapper.column_attrs:
        name = column.key
        history = state.attrs[name].history
        if not history.has_changes() or name in {"id", "version", "snapshot", "content_revision", "regression_key"}:
            continue
        if name == "api_result" and getattr(row, name):
            changes["automated"] = True
        elif name == "password_hash":
            changes["credentials_changed"] = True
        elif name in TRACK_VALUES:
            changes[name] = {"from": history.deleted[0] if history.deleted else None,
                             "to": getattr(row, name)}
        else:
            changes[name] = True
    return changes


def log_event(db, actor_id, action, resource_type, resource_id, project_id, changes):
    db.add(AuditLog(actor_id=actor_id, action=action, resource_type=resource_type,
                    resource_id=resource_id, project_id=project_id, changes=changes))
