import os
from datetime import timedelta


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///inventory.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.getenv("JWT_SECRET", "super-secret-jwt")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    DEFAULT_CURRENCY = os.getenv("CURRENCY", "EGP")
    ALLOW_NEGATIVE_STOCK = os.getenv("ALLOW_NEGATIVE_STOCK", "false").lower() == "true"
