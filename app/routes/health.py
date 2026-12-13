from flask import Blueprint, jsonify
from sqlalchemy import text
from app.extensions import db

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health_check():
    """Verify API and PostgreSQL database connectivity.
    ---
    tags:
      - System
    responses:
      200:
        description: Service and PostgreSQL database are healthy
      503:
        description: Database connection failed
    """
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok", "postgres": True}), 200
    except Exception as exc:
        return jsonify({"status": "degraded", "postgres": False, "error": str(exc)}), 503
