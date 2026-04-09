"""Flask-Login setup + login/logout routes."""
import hashlib
import secrets
from flask import (Blueprint, render_template, request,
                   redirect, url_for, flash)
from flask_login import (LoginManager, UserMixin,
                         login_user, logout_user, login_required)

login_manager = LoginManager()

class AdminUser(UserMixin):
    def __init__(self, user_id, username):
        self.id       = user_id
        self.username = username

@login_manager.user_loader
def load_user(user_id):
    from app.db import get_db
    row = get_db().execute(
        "SELECT id, username FROM admin WHERE id=?", (user_id,)
    ).fetchone()
    if row:
        return AdminUser(row["id"], row["username"])
    return None

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        from app.db import get_db
        row = get_db().execute(
            "SELECT id, username, password_hash FROM admin WHERE username=?",
            (username,)
        ).fetchone()
        if row and _check_password(password, row["password_hash"]):
            login_user(AdminUser(row["id"], row["username"]))
            return redirect(url_for("analytics.dashboard"))
        flash("Invalid credentials")
    return render_template("login.html")

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    h    = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}:{h}"

def _check_password(password: str, stored: str) -> bool:
    salt, h = stored.split(":", 1)
    return secrets.compare_digest(
        hashlib.sha256((salt + password).encode()).hexdigest(), h
    )

def init_app(app):
    login_manager.login_view = "auth.login"
    login_manager.init_app(app)
    app.register_blueprint(auth_bp)
