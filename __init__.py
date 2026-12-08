"""Application factory for MarketMate AI."""
from __future__ import annotations

import os
from dotenv import load_dotenv
from flask import Flask

from .db import close_db, ensure_db_initialized
from .routes import bp

load_dotenv()


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    default_db = "/tmp/marketmate.db" if os.getenv("VERCEL") else "marketmate.db"
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "marketmate-dev-secret-key-2026"),
        GEMINI_API_KEY=os.getenv("GEMINI_API_KEY", "").strip(),
        GEMINI_MODEL=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        DATABASE_PATH=os.getenv("DATABASE_PATH", default_db),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)

    ensure_db_initialized(app.config["DATABASE_PATH"])
    app.teardown_appcontext(close_db)
    app.register_blueprint(bp)

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    return app