from flask import Blueprint, jsonify
from werkzeug.security import generate_password_hash

from backend.database import db
from backend.db_models import User
from backend.auth import admin_required

admin_users_bp = Blueprint("admin_users", __name__, url_prefix="/admin/users")


@admin_users_bp.route("", methods=["GET"])
@admin_required
def list_users():
    users = User.query.all()
    return jsonify({
        "users": [
            {
                "user_id": u.user_id,
                "username": u.username,
                "email": u.email,
                "role": u.role,
                "active": u.is_active
            } for u in users
        ]
    })


@admin_users_bp.route("/<int:user_id>/deactivate", methods=["POST"])
@admin_required
def deactivate_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active = False
    db.session.commit()
    return jsonify({"message": "User deactivated"})


@admin_users_bp.route("/<int:user_id>/reset-password", methods=["POST"])
@admin_required
def reset_password(user_id):
    user = User.query.get_or_404(user_id)
    user.password_hash = generate_password_hash("Temp@123")
    db.session.commit()
    return jsonify({"message": "Password reset to Temp@123"})
