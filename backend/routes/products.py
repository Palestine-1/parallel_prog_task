from __future__ import annotations

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from ..extensions import db
from ..models import Product
from ..utils import log_action, role_required

bp = Blueprint("products", __name__)


@bp.route("/products", methods=["GET"])
@role_required()
def list_products():
    query = Product.query
    search = request.args.get("search")
    availability = request.args.get("availability")

    if search:
        like = f"%{search.lower()}%"
        query = query.filter(db.func.lower(Product.name).like(like) | db.func.lower(Product.sku).like(like))

    if availability == "low":
        query = query.filter(Product.quantity <= Product.low_stock_threshold)
    elif availability == "out":
        query = query.filter(Product.quantity <= 0)

    products = query.order_by(Product.name).all()
    return jsonify([product.to_dict() for product in products])


@bp.route("/products", methods=["POST"])
@role_required(["admin"])
def create_product():
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"message": "Name is required"}), 400

    product = Product(
        name=name,
        sku=(data.get("sku") or "").strip() or None,
        description=data.get("description"),
        unit_price=data.get("unit_price", 0),
        quantity=data.get("quantity", 0),
        low_stock_threshold=data.get("low_stock_threshold", 10),
        image_url=data.get("image_url"),
    )

    db.session.add(product)
    db.session.commit()

    admin_id = get_jwt_identity()
    log_action(admin_id, "create_product", {"product_id": product.id})
    return jsonify(product.to_dict()), 201


@bp.route("/products/<int:product_id>", methods=["PUT"])
@role_required(["admin"])
def update_product(product_id: int):
    product = Product.query.get_or_404(product_id)
    data = request.get_json() or {}

    for field in ["name", "description", "image_url", "sku"]:
        if field in data:
            value = data.get(field)
            if isinstance(value, str):
                value = value.strip()
            setattr(product, field, value)

    if "unit_price" in data:
        product.unit_price = data.get("unit_price", product.unit_price)

    if "quantity" in data:
        product.quantity = data.get("quantity", product.quantity)

    if "low_stock_threshold" in data:
        product.low_stock_threshold = data.get("low_stock_threshold", product.low_stock_threshold)

    db.session.commit()

    admin_id = get_jwt_identity()
    log_action(admin_id, "update_product", {"product_id": product.id})
    return jsonify(product.to_dict())


@bp.route("/products/<int:product_id>", methods=["DELETE"])
@role_required(["admin"])
def delete_product(product_id: int):
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()

    admin_id = get_jwt_identity()
    log_action(admin_id, "delete_product", {"product_id": product.id})
    return jsonify({"message": "Product deleted"})
