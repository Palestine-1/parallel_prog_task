from __future__ import annotations

import csv
import io
from datetime import datetime, timedelta

from flask import Blueprint, Response, jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity
from sqlalchemy import func

from ..extensions import db
from ..models import AuditLog, Product, Sale, User
from ..utils import parse_datetime, role_required

bp = Blueprint("reports", __name__)


@bp.route("/reports/dashboard", methods=["GET"])
@role_required(["admin"])
def dashboard():
    now = datetime.utcnow()
    start_day = datetime(now.year, now.month, now.day)
    start_week = start_day - timedelta(days=now.weekday())
    start_month = datetime(now.year, now.month, 1)

    daily_total = _total_sales_since(start_day)
    weekly_total = _total_sales_since(start_week)
    monthly_total = _total_sales_since(start_month)

    recent_sales = (
        Sale.query.order_by(Sale.created_at.desc()).limit(10).all()
    )
    recent_actions = (
        AuditLog.query.order_by(AuditLog.created_at.desc()).limit(10).all()
    )

    low_stock = Product.query.filter(Product.quantity <= Product.low_stock_threshold).all()

    return jsonify(
        {
            "totals": {
                "daily": float(daily_total),
                "weekly": float(weekly_total),
                "monthly": float(monthly_total),
            },
            "recent_sales": [sale.to_dict() for sale in recent_sales],
            "recent_actions": [log.to_dict() for log in recent_actions],
            "low_stock_alerts": [product.to_dict() for product in low_stock],
        }
    )


def _total_sales_since(start: datetime):
    total = db.session.query(func.coalesce(func.sum(Sale.total_amount), 0)).filter(Sale.created_at >= start).scalar()
    return total or 0


@bp.route("/reports/sales", methods=["GET"])
@role_required()
def sales_report():
    start_date = parse_datetime(request.args.get("from"))
    end_date = parse_datetime(request.args.get("to"))
    employee = request.args.get("employee")
    as_csv = request.args.get("export") == "csv"

    query = Sale.query
    if start_date:
        query = query.filter(Sale.created_at >= start_date)
    if end_date:
        query = query.filter(Sale.created_at <= end_date)
    if employee:
        query = query.filter(Sale.user_id == int(employee))

    claims = get_jwt()
    user_id = get_jwt_identity()
    if claims.get("role") != "admin":
        query = query.filter(Sale.user_id == user_id)

    sales = query.order_by(Sale.created_at.desc()).all()

    if not as_csv:
        return jsonify([sale.to_dict() for sale in sales])

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["sale_id", "employee", "created_at", "discount", "total"])
    for sale in sales:
        writer.writerow(
            [
                sale.id,
                sale.user.display_name or sale.user.username if sale.user else "-",
                sale.created_at.isoformat() if sale.created_at else "",
                float(sale.discount_amount or 0),
                float(sale.total_amount),
            ]
        )

    response = Response(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=sales-report.csv"
    return response
