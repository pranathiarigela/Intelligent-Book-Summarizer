from flask import Blueprint, send_file
from backend.database import db
from backend.auth import admin_required

admin_backup_bp = Blueprint("admin_backup", __name__, url_prefix="/admin/backup")


@admin_backup_bp.route("/download", methods=["GET"])
@admin_required
def download_backup():
    db_path = db.engine.url.database
    return send_file(
        db_path,
        as_attachment=True,
        download_name="database_backup.sqlite"
    )
