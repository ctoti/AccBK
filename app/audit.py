from flask_login import current_user

from app import db
from app.models import AuditLog


def log_action(action, entity_type, entity_id=None, details=None):
    user_id = current_user.id if getattr(current_user, "is_authenticated", False) else None
    db.session.add(
        AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
        )
    )
