from __future__ import annotations

import json
from datetime import datetime
from functools import wraps
from typing import Any, Callable, Iterable

from flask import current_app, jsonify
from flask_jwt_extended import get_jwt, verify_jwt_in_request

from .extensions import db
from .models import AuditLog


def role_required(roles: Iterable[str] | None = None) -> Callable:
    roles = set(roles or [])

    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapper(*args: Any, **kwargs: Any):
            verify_jwt_in_request()
            claims = get_jwt()
            if roles and claims.get("role") not in roles:
                return jsonify({"message": "Unauthorized"}), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def log_action(user_id: int, action_type: str, details: dict[str, Any]) -> None:
    entry = AuditLog(user_id=user_id, action_type=action_type, details=json.dumps(details))
    db.session.add(entry)
    db.session.commit()
    current_app.logger.info("%s by user %s", action_type, user_id)


def parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None
