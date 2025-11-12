from __future__ import annotations

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from ..extensions import db
from ..models import Product, StockAdjustment
from ..utils import log_action, role_required

bp = Blueprint("stock", __name__)


@bp.route("/stock-adjustments", methods=["POST"])
@role_required()
def create_stock_adjustment():
    data = request.get_json() or {}
    product_id = data.get("product_id")
    change = int(data.get("change") or 0)
    reason = data.get("reason") or "adjustment"

    if not product_id or change == 0:
        return jsonify({"message": "Product and non-zero change are required"}), 400

    product = Product.query.get_or_404(product_id)
    product.quantity = product.quantity + change

    adjustment = StockAdjustment(
        product_id=product.id,
        user_id=get_jwt_identity(),
        change=change,
        reason=reason,
    )
    db.session.add(adjustment)
    db.session.commit()

    log_action(adjustment.user_id, "stock_adjustment", {"product_id": product.id, "change": change})
    return jsonify(adjustment.to_dict()), 201


@bp.route("/stock-adjustments", methods=["GET"])
@role_required(["admin"])
def list_adjustments():
    adjustments = StockAdjustment.query.order_by(StockAdjustment.created_at.desc()).all()
    return jsonify([adj.to_dict() for adj in adjustments])
