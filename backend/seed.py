from __future__ import annotations

from flask import Flask

from .app import create_app
from .extensions import db
from .models import Product, User


def run_seed(app: Flask) -> None:
    with app.app_context():
        db.drop_all()
        db.create_all()

        admin = User(username="admin", role="admin", display_name="Manager")
        admin.set_password("Admin@123")
        employee = User(username="emp1", role="employee", display_name="Ali")
        employee.set_password("Emp@1234")

        db.session.add_all([admin, employee])

        products = [
            Product(name="صابون سائل", unit_price=25, quantity=50, low_stock_threshold=10),
            Product(name="مطهر أرضيات", unit_price=45, quantity=20, low_stock_threshold=5),
            Product(name="مسحوق غسيل", unit_price=60, quantity=35, low_stock_threshold=8),
        ]
        db.session.add_all(products)
        db.session.commit()
        print("Seed data created.")


if __name__ == "__main__":
    application = create_app()
    run_seed(application)
