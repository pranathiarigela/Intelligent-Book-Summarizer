from flask import Blueprint, jsonify
from sqlalchemy import func
from backend.database import db
from backend.db_models import User, Book, Summary
from backend.auth import admin_required

admin_analytics_bp = Blueprint(
    "admin_analytics",
    __name__,
    url_prefix="/admin/analytics"
)

@admin_analytics_bp.route("/overview", methods=["GET"])
@admin_required
def overview():
    return jsonify({
        "total_users": User.query.count(),
        "total_books": Book.query.count(),
        "total_summaries": Summary.query.count()
    })

@admin_analytics_bp.route("/timeline", methods=["GET"])
@admin_required
def timeline():
    rows = (
        db.session.query(
            func.date(Summary.created_at),
            func.count(Summary.summary_id)
        )
        .group_by(func.date(Summary.created_at))
        .order_by(func.date(Summary.created_at))
        .all()
    )

    return jsonify([
        {"date": str(d), "count": c} for d, c in rows
    ])
