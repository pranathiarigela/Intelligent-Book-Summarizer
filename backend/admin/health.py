from flask import Blueprint, jsonify
import os

from backend.database import db
from backend.db_models import User, Book, Summary
from backend.auth import admin_required

admin_health_bp = Blueprint("admin_health", __name__, url_prefix="/admin/health")


@admin_health_bp.route("", methods=["GET"])
@admin_required
def health():
    db_path = db.engine.url.database
    size_mb = round(os.path.getsize(db_path) / (1024 * 1024), 2)

    return jsonify({
        "database_size_mb": size_mb,
        "users": User.query.count(),
        "books": Book.query.count(),
        "summaries": Summary.query.count()
    })
