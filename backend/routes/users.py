from __future__ import annotations

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from ..extensions import db
from ..models import User
from ..utils import log_action, role_required

bp = Blueprint("users", __name__)


@bp.route("/users", methods=["GET"])
@role_required(["admin"])
def list_users():
    users = User.query.order_by(User.username).all()
    return jsonify([user.to_dict() for user in users])


@bp.route("/users", methods=["POST"])
@role_required(["admin"])
def create_user():
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    role = data.get("role") or "employee"
    display_name = data.get("display_name")

    if not username or not password:
        return jsonify({"message": "Username and password are required"}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({"message": "Username already exists"}), 400

    user = User(username=username, role=role, display_name=display_name)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    admin_id = get_jwt_identity()
    log_action(admin_id, "create_user", {"user_id": user.id, "username": username, "role": role})
    return jsonify(user.to_dict()), 201


@bp.route("/users/<int:user_id>", methods=["PUT"])
@role_required(["admin"])
def update_user(user_id: int):
    user = User.query.get_or_404(user_id)
    data = request.get_json() or {}

    if "username" in data:
        new_username = (data.get("username") or "").strip()
        if not new_username:
            return jsonify({"message": "Username cannot be empty"}), 400
        if new_username != user.username and User.query.filter_by(username=new_username).first():
            return jsonify({"message": "Username already exists"}), 400
        user.username = new_username

    if "role" in data:
        user.role = data.get("role") or user.role

    if "display_name" in data:
        user.display_name = data.get("display_name")

    if password := data.get("password"):
        user.set_password(password)

    db.session.commit()

    admin_id = get_jwt_identity()
    log_action(admin_id, "update_user", {"user_id": user.id})
    return jsonify(user.to_dict())


@bp.route("/users/<int:user_id>", methods=["DELETE"])
@role_required(["admin"])
def delete_user(user_id: int):
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()

    admin_id = get_jwt_identity()
    log_action(admin_id, "delete_user", {"user_id": user.id})
    return jsonify({"message": "User deleted"})


@bp.route("/users/<int:user_id>/reset-password", methods=["POST"])
@role_required(["admin"])
def reset_password(user_id: int):
    user = User.query.get_or_404(user_id)
    data = request.get_json() or {}
    new_password = data.get("password")
    if not new_password:
        return jsonify({"message": "Password is required"}), 400
    user.set_password(new_password)
    db.session.commit()

    admin_id = get_jwt_identity()
    log_action(admin_id, "reset_password", {"user_id": user.id})
    return jsonify({"message": "Password reset"})
