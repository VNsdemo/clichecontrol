import json
from app.models.audit import AuditLog

def write_audit(db, *, user, action: str, entity_type: str, entity_id=None, details=None, request=None):
    db.add(AuditLog(
        actor_id=getattr(user, "id", None),
        actor_username=getattr(user, "username", "system"),
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details_json=json.dumps(details or {}, ensure_ascii=False, default=str),
        ip_address=(request.client.host if request and request.client else None),
    ))
