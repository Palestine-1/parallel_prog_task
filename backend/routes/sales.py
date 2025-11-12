from __future__ import annotations

from decimal import Decimal

from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity

from ..extensions import db
from ..models import Product, Sale, SaleItem
from ..utils import log_action, parse_datetime, role_required

bp = Blueprint("sales", __name__)


def _to_decimal(value) -> Decimal:
    try:
        return Decimal(str(value))
    except Exception:
        return Decimal("0")


@bp.route("/sales", methods=["POST"])
@role_required()
def create_sale():
    data = request.get_json() or {}
    items_data = data.get("items") or []
    discount_amount = _to_decimal(data.get("discount_amount") or 0)
    discount_percent = data.get("discount_percent")
    user_id = get_jwt_identity()

    if not items_data:
        return jsonify({"message": "No items provided"}), 400

    sale = Sale(user_id=user_id, total_amount=Decimal("0"), discount_amount=Decimal("0"))
    total = Decimal("0")
    allow_negative = current_app.config.get("ALLOW_NEGATIVE_STOCK", False)

    for item_data in items_data:
        product_id = item_data.get("product_id")
        quantity = int(item_data.get("quantity") or 0)
        if not product_id or quantity <= 0:
            return jsonify({"message": "Invalid item payload"}), 400

        product = Product.query.get(product_id)
        if not product:
            return jsonify({"message": f"Product {product_id} not found"}), 404

        if not allow_negative and product.quantity < quantity:
            return jsonify({"message": f"Insufficient stock for {product.name}"}), 400

        unit_price = _to_decimal(item_data.get("unit_price") or product.unit_price)
        line_total = unit_price * quantity
        total += line_total

        product.quantity = product.quantity - quantity

        sale_item = SaleItem(
            product_id=product.id,
            unit_price=unit_price,
            quantity=quantity,
            line_total=line_total,
        )
        sale.items.append(sale_item)

    if discount_percent is not None:
        discount_amount = total * Decimal(str(discount_percent)) / Decimal("100")

    sale.total_amount = max(total - discount_amount, Decimal("0"))
    sale.discount_amount = discount_amount

    db.session.add(sale)
    db.session.commit()

    log_action(user_id, "create_sale", {"sale_id": sale.id, "total": float(sale.total_amount)})
    return jsonify(sale.to_dict()), 201


@bp.route("/sales", methods=["GET"])
@role_required()
def list_sales():
    claims = get_jwt()
    user_id = get_jwt_identity()
    query = Sale.query

    if claims.get("role") != "admin":
        query = query.filter(Sale.user_id == user_id)
    else:
        employee = request.args.get("employee")
        if employee:
            query = query.filter(Sale.user_id == int(employee))

    start_date = parse_datetime(request.args.get("from"))
    end_date = parse_datetime(request.args.get("to"))
    if start_date:
        query = query.filter(Sale.created_at >= start_date)
    if end_date:
        query = query.filter(Sale.created_at <= end_date)

    sales = query.order_by(Sale.created_at.desc()).all()
    return jsonify([sale.to_dict() for sale in sales])
