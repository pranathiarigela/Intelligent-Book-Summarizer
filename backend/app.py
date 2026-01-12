from flask import Flask, request, jsonify, session, abort
from werkzeug.utils import secure_filename
from sqlalchemy import or_

from .config import Config
from .database import db
from .db_models import Book, UserBook, Summary, User
from .auth import (
    register_user,
    login_user,
    logout_user,
    is_logged_in,
    current_user_id,
    is_admin
)
from .file_utils import (
    extract_text_from_txt,
    extract_text_from_pdf,
    extract_text_from_docx,
    validate_extracted_text
)
from .hash_utils import generate_content_hash
from werkzeug.security import generate_password_hash
from backend.text_chunker import chunk_text
from backend.text_preprocessing import preprocess_text

import time
import traceback
import re,difflib
from flask import send_file
from backend.utils.export_utils import generate_txt, generate_pdf
from backend.utils.bullet_formatter import to_bullet_points
import difflib

def is_significantly_different(old_text, new_text, threshold=0.95):
    ratio = difflib.SequenceMatcher(None, old_text, new_text).ratio()
    return ratio < threshold
import logging

logging.basicConfig(
    filename="logs/app.log",
    level=logging.ERROR,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from backend.models.bart_summarizer import BartSummarizer
summarizer = BartSummarizer()

# ---------- OPTIONAL POST PROCESSOR (SAFE) ----------
try:
    from backend.utils.summary_postprocess import SummaryPostProcessor
except ImportError:
    SummaryPostProcessor = None

# -------------------- CONSTANTS --------------------
ALLOWED_EXTENSIONS = {"txt", "pdf", "docx"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


# -------------------- HELPERS --------------------
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def login_required():
    if not is_logged_in():
        abort(401)


def admin_required():
    if not is_logged_in() or not is_admin():
        abort(403)
def sentence_diff(old, new):
    old_sentences = re.split(r'(?<=[.!?])\s+', old)
    new_sentences = re.split(r'(?<=[.!?])\s+', new)

    diff = difflib.SequenceMatcher(None, old_sentences, new_sentences)

    output = []
    for tag, i1, i2, j1, j2 in diff.get_opcodes():
        if tag == "equal":
            for s in old_sentences[i1:i2]:
                output.append(f"<div style='color:#444'>• {s}</div>")
        elif tag == "delete":
            for s in old_sentences[i1:i2]:
                output.append(f"<div style='color:#c62828'>− {s}</div>")
        elif tag == "insert":
            for s in new_sentences[j1:j2]:
                output.append(f"<div style='color:#2e7d32'>+ {s}</div>")
        elif tag == "replace":
            for s in old_sentences[i1:i2]:
                output.append(f"<div style='color:#c62828'>− {s}</div>")
            for s in new_sentences[j1:j2]:
                output.append(f"<div style='color:#2e7d32'>+ {s}</div>")

    return "<br>".join(output)

# -------------------- APP FACTORY --------------------
def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    with app.app_context():
        db.create_all()

    post_processor = (
        SummaryPostProcessor(min_words=40, max_words=120)
        if SummaryPostProcessor else None
    )
    from backend.admin.analytics import admin_analytics_bp
    from backend.admin.users import admin_users_bp
    from backend.admin.health import admin_health_bp
    from backend.admin.backup import admin_backup_bp

    app.register_blueprint(admin_analytics_bp)
    app.register_blueprint(admin_users_bp)
    app.register_blueprint(admin_health_bp)
    app.register_blueprint(admin_backup_bp)
    limiter = Limiter(
        get_remote_address,
        app=app,
        default_limits=["100 per hour"]
    )

    # =================================================
    # AUTH
    # =================================================
    @app.route("/me", methods=["GET"])
    def me():
        if "user_id" not in session:
            return {"authenticated": False}, 401
        return {
            "authenticated": True,
            "user_id": session["user_id"],
            "role": session["role"],
        }

    @app.route("/register", methods=["POST"])
    def register():
        data = request.json
        ok, msg = register_user(
            data.get("username"),
            data.get("email"),
            data.get("password")
        )
        return jsonify({"message": msg}), 200 if ok else 400

    @app.route("/login", methods=["POST"])
    @limiter.limit("10 per minute")

    def login():
        data = request.json
        ok, msg = login_user(
            data.get("email"),
            data.get("password")
        )

        if not ok:
            return jsonify({"message": msg}), 401

        return jsonify({
            "message": msg,
            "role": session.get("role")  # <-- THIS IS THE FIX
        }), 200

    @app.route("/logout", methods=["POST"])
    @limiter.limit("10 per minute")

    def logout():
        login_required()
        logout_user()
        return jsonify({"message": "Logged out"})

    # =================================================
    # BOOK LIST
    # =================================================
    @app.route("/books", methods=["GET"])
    @limiter.limit("40 per minute")

    def get_books():
        login_required()
        page = request.args.get("page", default=1, type=int)
        page_size = request.args.get("page_size", default=10, type=int)
        summary_status = request.args.get("summary_status", default="all")

        search = request.args.get("search", "")
        sort_by = request.args.get("sort", "date_desc")

        query = Book.query if is_admin() else (
            Book.query.join(UserBook)
            .filter(UserBook.user_id == current_user_id())
        )

        if search:
            query = query.filter(
                or_(
                    Book.title.ilike(f"%{search}%"),
                    Book.author.ilike(f"%{search}%")
                )
            )
        # 🧠 Summary status filter
        if summary_status == "summarized":
            query = query.filter(
                Book.book_id.in_(
                    db.session.query(Summary.book_id)
                )
            )
        elif summary_status == "unsummarized":
            query = query.filter(
                ~Book.book_id.in_(
                    db.session.query(Summary.book_id)
                )
            )
        if sort_by == "title_asc":
            query = query.order_by(Book.title.asc())
        elif sort_by == "title_desc":
            query = query.order_by(Book.title.desc())
        elif sort_by == "date_asc":
            query = query.order_by(Book.created_at.asc())
        else:
            query = query.order_by(Book.created_at.desc())

        total = query.count()

        books = query.offset((page - 1) * page_size).limit(page_size).all()

        results = []
        for b in books:
            results.append({
                "book_id": b.book_id,
                "title": b.title,
                "author": b.author,
                "uploaded": b.created_at.isoformat(),
                "has_summary": Summary.query.filter_by(book_id=b.book_id).count() > 0
            })

        return jsonify({
            "books": results,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size
            }
        })

    # =================================================
    # BOOK DETAILS
    # =================================================
    @app.route("/books/<int:book_id>/details", methods=["GET"])
    @limiter.limit("30 per minute")

    def book_details(book_id):
        login_required()
        book = Book.query.get_or_404(book_id)

        if not is_admin():
            if not UserBook.query.filter_by(
                user_id=current_user_id(),
                book_id=book.book_id
            ).first():
                abort(403)

        text = book.original_text
        return jsonify({
            "title": book.title,
            "author": book.author,
            "file_type": book.file_type,
            "uploaded_date": book.created_at.strftime("%Y-%m-%d %H:%M"),
            "word_count": len(text.split()),
            "char_count": len(text),
            "line_count": len(text.splitlines())
        })
    @app.route("/books/<int:book_id>", methods=["DELETE"])
    @limiter.limit("30 per minute")

    def delete_book(book_id):
        login_required()

        book = Book.query.get_or_404(book_id)

        if not is_admin():
            link = UserBook.query.filter_by(
                user_id=current_user_id(),
                book_id=book_id
            ).first()
            if not link:
                abort(403)

        Summary.query.filter_by(book_id=book_id).delete()
        UserBook.query.filter_by(book_id=book_id).delete()
        db.session.delete(book)
        db.session.commit()

        return jsonify({"message": "Book deleted"})

    # =================================================
    @app.route("/books/<int:book_id>/summarize", methods=["POST"])
    @limiter.limit("50 per minute")

    def summarize_book(book_id):
        login_required()
        book = Book.query.get_or_404(book_id)

        if not is_admin():
            if not UserBook.query.filter_by(
                user_id=current_user_id(),
                book_id=book.book_id
            ).first():
                abort(403)

        try:
            
            start = time.time()
            text = book.original_text.strip()

        # -----------------------------
        # USER OPTIONS FROM FRONTEND
        # -----------------------------
            data = request.json or {}
            from backend.utils.validators import validate_summary_request

            errors = validate_summary_request(data)
            if errors:
                return jsonify({
                    "error": "Validation failed",
                    "details": errors
            }), 400

            length = data.get("length", "medium")        # short | medium | long
            summary_type = data.get("type", "paragraph").lower().strip() # paragraph | bullet
            level = data.get("level", "concise")         # concise | detailed

        # -----------------------------
        # LENGTH CONTROL
        # -----------------------------
            if length == "short":
                max_len, min_len = 90, 40
            elif length == "long":
                max_len, min_len = 240, 130
            else:
                max_len, min_len = 150, 70

        # Detail level tweak
            if level == "detailed":
                max_len += 40
                min_len += 20

        # SAFETY: avoid OOM / crash
            safe_text = text[:2000]

        # -----------------------------
        # BART SUMMARIZATION
        # -----------------------------
            summary_text = summarizer.summarize(
                safe_text,
                max_length=max_len,
                min_length=min_len
            )

        # -----------------------------
        # BULLET POINT CONVERSION
        # -----------------------------
            final_text = summary_text
            if summary_type in ("bullet","bullets","bullet points"):
                final_text = to_bullet_points(summary_text)
            else:
                final_text = summary_text
            summary_length=len(final_text.split())
        # VERSIONING (Task 13)
            # -----------------------------
            # TASK 15: AVOID DUPLICATE VERSIONS
            # -----------------------------
            last_summary = (
                Summary.query
                .filter_by(book_id=book.book_id)
                .order_by(Summary.version.desc())
                .first()
            )
            
            if last_summary:
                if not is_significantly_different(last_summary.summary_text, final_text):
                    return jsonify({
                        "summary": last_summary.summary_text,
                        "summary_id": last_summary.summary_id,
                        "version": last_summary.version,
                        "length": last_summary.summary_length,
                        "note": "Existing summary reused (no significant change)",
                        "time_taken": round(time.time() - start, 2)
                    })

        # -----------------------------
            # VERSION NUMBER (int only)
            # -----------------------------
            last_version = last_summary.version if last_summary else 0

            summary = Summary(
                book_id=book.book_id,
                user_id=current_user_id(),
                summary_text=final_text,
                summary_length=summary_length,
                model_used="bart-large-cnn",
                parameters=data,
                version=last_version + 1
            )

            db.session.add(summary)
            db.session.commit()

            return jsonify({
                "summary": final_text,
                "summary_id": summary.summary_id,
                "version": summary.version,
                "length": summary_length,
                "time_taken": round(time.time() - start, 2)
            })

        except Exception as model_error:
            logging.exception("Summarization failed")  # ← ADD THIS LINE

            return jsonify({
                "error": "Model failed",
                "message": (
                    "Summary generation failed. "
                    "Try shorter text, medium length, or paragraph style."
                )
            }), 503

    # SUMMARY GENERATION (TASK 13 CORE)
    # =================================================
    # SUMMARY MANAGEMENT
    # =================================================
    @app.route("/books/<int:book_id>/summaries", methods=["GET"])
    @limiter.limit("30 per minute")
    def get_book_summaries(book_id):
        login_required()

        if not is_admin():
            if not UserBook.query.filter_by(
                user_id=current_user_id(),
                book_id=book_id
            ).first():
                abort(403)

        summaries = Summary.query.filter_by(book_id=book_id).order_by(
            Summary.created_at.desc()
        ).all()

        return jsonify({
            "summaries": [
                {
                    "summary_id": s.summary_id,
                    "version": s.version,
                    "model": s.model_used,
                    "length": s.summary_length,
                    "created_at": s.created_at.isoformat()
                } for s in summaries
            ]
        })

    @app.route("/summaries/<int:summary_id>", methods=["GET"])
    @limiter.limit("20 per minute")
    def get_summary(summary_id):
        login_required()
        s = Summary.query.get_or_404(summary_id)
        return jsonify({
            "summary_text": s.summary_text,
            "version": s.version,
            "model": s.model_used,
            "created_at": s.created_at.isoformat()
        })

    @app.route("/summaries/<int:summary_id>", methods=["DELETE"])
    @limiter.limit("20 per minute")
    def delete_summary(summary_id):
        admin_required()
        s = Summary.query.get_or_404(summary_id)
        db.session.delete(s)
        db.session.commit()
        return jsonify({"message": "Summary deleted"})

    # =================================================
    # ADMIN ANALYTICS
    # =================================================
    @app.route("/admin/analytics", methods=["GET"])
    def admin_analytics():
        admin_required()

        total = Summary.query.count()
        avg_len = db.session.query(
            db.func.avg(Summary.summary_length)
        ).scalar() or 0

        active = (
            db.session.query(User.username, db.func.count(Summary.summary_id))
            .join(Summary, Summary.user_id == User.user_id)
            .group_by(User.username)
            .order_by(db.func.count(Summary.summary_id).desc())
            .limit(5)
            .all()
        )

        return jsonify({
            "total_summaries": total,
            "average_length": round(avg_len, 2),
            "most_active_users": [
                {"username": u, "summaries": c} for u, c in active
            ]
        })

    # =================================================
    # FILE UPLOAD
    # =================================================
    @app.route("/upload/file", methods=["POST"])
    @limiter.limit("40 per minute")

    def upload_file():
        login_required()
        
        if "file" not in request.files:
            return jsonify({"error": "No file"}), 400

        file = request.files["file"]
        if file.content_length and file.content_length > MAX_FILE_SIZE:
            return jsonify({
                "error": "File too large",
                "message": "Maximum allowed size is 10MB"
            }), 400


        if file.filename == "":
            return jsonify({"error": "Empty filename"}), 400

        if not allowed_file(file.filename):
            return jsonify({"error": "Invalid file type"}), 400

        ext = file.filename.rsplit(".", 1)[1].lower()

        try:
            if ext == "txt":
                text = extract_text_from_txt(file)
                if len(text.strip()) < 100:
                    return jsonify({
                    "error": "Text too short",
                    "message": "Please upload a larger document"
                }), 400
            elif ext == "pdf":
                text = extract_text_from_pdf(file)
                if len(text.strip()) < 100:
                    return jsonify({
                        "error": "Text too short",
                        "message": "Please upload a larger document"
                    }), 400
            elif ext == "docx":
                text = extract_text_from_docx(file)
                if len(text.strip()) < 100:
                    return jsonify({
                        "error": "Text too short",
                        "message": "Please upload a larger document"
                    }), 400
            else:
                return jsonify({"error": "Unsupported file type"}), 400
        except Exception as e:
            logging.exception("File extraction failed")  # ← ADD THIS
            return jsonify({
                "error": "File processing failed",
                "message": "Unable to read the file. Please try another document."
            }), 500


        #text = preprocess_text(text)

        try:
            text = validate_extracted_text(text)
        except Exception as e:
            return jsonify({"error": str(e)}), 400

        content_hash = generate_content_hash(text[:50_000])

        book = Book.query.filter_by(content_hash=content_hash).first()

        if not book:
            book = Book(
                title=secure_filename(file.filename),
                original_text=text,
                file_type=ext,
                content_hash=content_hash
            )
            db.session.add(book)
            db.session.commit()

        if not UserBook.query.filter_by(
            user_id=current_user_id(),
            book_id=book.book_id
        ).first():
            db.session.add(UserBook(
                user_id=current_user_id(),
                book_id=book.book_id
            ))
            db.session.commit()

        return jsonify({"message": "File uploaded successfully"})

    @app.route("/summaries/<int:summary_id>/export", methods=["GET"])
    @limiter.limit("40 per minute")
    def export_summary(summary_id):
        login_required()

        format_type = request.args.get("format", "txt")
        include_original = request.args.get("include_original", "false").lower() == "true"

        summary = Summary.query.get_or_404(summary_id)
        book = Book.query.get_or_404(summary.book_id)

        # Authorization
        if not is_admin():
            link = UserBook.query.filter_by(
                user_id=current_user_id(),
                book_id=book.book_id
            ).first()
            if not link:
                abort(403)

        if format_type == "pdf":
            file_data = generate_pdf(
                summary.summary_text,
                title=book.title,
                author=book.author,
                include_original=include_original,
                original_text=book.original_text
            )
            return send_file(
                file_data,
                as_attachment=True,
                download_name=f"{book.title}_summary.pdf",
                mimetype="application/pdf"
            )

        # Default: TXT
        file_data = generate_txt(
            summary.summary_text,
            title=book.title,
            author=book.author,
            include_original=include_original,
            original_text=book.original_text,
            generated_at=summary.created_at,
            version=summary.version,
            model=summary.model_used
        )
        return send_file(
            file_data,
            as_attachment=True,
            download_name=f"{book.title}_summary.txt",
            mimetype="text/plain"
    )

    @app.route("/books/<int:book_id>/summary-history", methods=["GET"])
    def summary_history(book_id):
        login_required()

        if not is_admin():
            if not UserBook.query.filter_by(
                user_id=current_user_id(),
                book_id=book_id
            ).first():
                abort(403)

        summaries = Summary.query.filter_by(book_id=book_id).order_by(
            Summary.version.desc()
        ).all()

        return jsonify({
            "summaries": [
                {
                    "summary_id": s.summary_id,
                    "version": s.version,
                    "model": s.model_used,
                    "created_at": s.created_at.isoformat(),
                    "is_favorite": s.is_favorite,
                    "is_default": s.is_default
                } for s in summaries
            ]
        })

    @app.route("/summaries/compare", methods=["GET"])
    @limiter.limit("40 per minute")
    def compare_summaries():
        login_required()

        id1 = request.args.get("id1", type=int)
        id2 = request.args.get("id2", type=int)

        s1 = Summary.query.get_or_404(id1)
        s2 = Summary.query.get_or_404(id2)

        diff_html = sentence_diff(
            s1.summary_text,
            s2.summary_text
        )

        return jsonify({
            "diff_html": diff_html,
            "version_1": s1.version,
            "version_2": s2.version
        })

    @app.route("/summaries/<int:summary_id>/favorite", methods=["POST"])
    def mark_favorite(summary_id):
        login_required()

        s = Summary.query.get_or_404(summary_id)
        s.is_favorite = True
        db.session.commit()

        return jsonify({"message": "Marked as favorite"})

    @app.route("/summaries/<int:summary_id>/set-default", methods=["POST"])
    def set_default(summary_id):
        login_required()

        s = Summary.query.get_or_404(summary_id)

        Summary.query.filter_by(
            book_id=s.book_id,
            is_default=True
        ).update({"is_default": False})

        s.is_default = True
        db.session.commit()

        return jsonify({"message": "Default summary set"})

    @app.route("/summaries/<int:summary_id>/restore", methods=["POST"])
    def restore_summary(summary_id):
        login_required()

        old = Summary.query.get_or_404(summary_id)

        last_version = (
            db.session.query(db.func.max(Summary.version))
            .filter_by(book_id=old.book_id)
            .scalar()
        ) or 0

        new_summary = Summary(
            book_id=old.book_id,
            user_id=old.user_id,
            summary_text=old.summary_text,
            summary_length=old.summary_length,
            model_used=old.model_used,
            parameters=old.parameters,
            version=last_version + 1
        )

        db.session.add(new_summary)
        db.session.commit()

        return jsonify({"message": "Summary restored as new version"})

    # ================= ADMIN DASHBOARD =================

    @app.route("/admin/dashboard", methods=["GET"])
    def admin_dashboard():
        admin_required()

        total_users = User.query.count()
        total_books = Book.query.count()
        total_summaries = Summary.query.count()

        # Usage over time (daily summaries)
        daily_usage = (
            db.session.query(
                db.func.date(Summary.created_at),
                db.func.count(Summary.summary_id)
            )
            .group_by(db.func.date(Summary.created_at))
            .all()
        )

        return jsonify({
            "total_users": total_users,
            "total_books": total_books,
            "total_summaries": total_summaries,
            "usage": [
                {"date": str(d), "count": c} for d, c in daily_usage
            ]
        })

    @app.route("/admin/users", methods=["GET"])
    def admin_users():
        admin_required()

        users = User.query.all()
        return jsonify({
            "users": [
                {
                    "user_id": u.user_id,
                    "username": u.username,
                    "email": u.email,
                    "role": u.role,
                    "is_active": getattr(u, "is_active", True)
                }
                for u in users
            ]
        })


    @app.route("/admin/users/<int:user_id>/deactivate", methods=["POST"])
    def deactivate_user(user_id):
        admin_required()

        user = User.query.get_or_404(user_id)
        user.is_active = False
        db.session.commit()
        return jsonify({"message": "User deactivated"})

    @app.route("/admin/users/<int:user_id>/activate", methods=["POST"])
    def activate_user(user_id):
        admin_required()

        user = User.query.get_or_404(user_id)
        user.is_active = True
        db.session.commit()

        return jsonify({"message": "User activated"})

    @app.route("/admin/users/<int:user_id>/reset-password", methods=["POST"])
    def reset_password(user_id):
        admin_required()

        user = User.query.get_or_404(user_id)
        new_password = "Temp@123"
        user.password_hash = generate_password_hash(new_password)
        db.session.commit()

        return jsonify({
            "message": "Password reset",
            "temporary_password": new_password
        })

    @app.route("/admin/backup", methods=["GET"])
    def backup_database():
        admin_required()

        return send_file(
            "app.db",
            as_attachment=True,
            download_name="backup.db"
        )

    # ---------------- GLOBAL ERROR HANDLERS ----------------

    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"error": "Invalid request", "message": str(e)}), 400

    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({"error": "Unauthorized", "message": "Please login first"}), 401

    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({"error": "Forbidden", "message": "You do not have permission"}), 403

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(500)
    def server_error(e):
        logging.exception("Unhandled server error")  # ← ADD THIS
        return jsonify({
            "error": "Internal server error",
            "message": "Something went wrong. Please try again later."
        }), 500
    @app.errorhandler(429)
    def too_many_requests(e):
        return jsonify({
            "error": "Too many requests",
            "message": "You are making requests too quickly. Please wait a minute."
        }), 42

    return app

# -------------------- ENTRY POINT --------------------
if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, use_reloader=False)
