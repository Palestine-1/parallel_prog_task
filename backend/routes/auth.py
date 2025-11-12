from __future__ import annotations

from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token

from ..extensions import db
from ..models import User
from ..utils import log_action

bp = Blueprint("auth", __name__)


@bp.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"message": "Username and password are required"}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"message": "Invalid credentials"}), 401

    user.last_login = datetime.utcnow()
    db.session.commit()

    token = create_access_token(identity=user.id, additional_claims={"role": user.role})
    log_action(user.id, "login", {"username": user.username})
    return jsonify({"token": token, "role": user.role, "user": user.to_dict()})
