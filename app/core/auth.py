"""Flask-Login setup + login/logout routes."""
import hashlib
import secrets
import base64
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

_PBKDF2_ITERS = 260_000  # OWASP 2024 recommendation for PBKDF2-SHA256

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk   = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _PBKDF2_ITERS)
    # Format: pbkdf2$<iters>$<salt_b64>$<dk_b64>
    return (f"pbkdf2${_PBKDF2_ITERS}"
            f"${base64.b64encode(salt).decode()}"
            f"${base64.b64encode(dk).decode()}")

def _check_password(password: str, stored: str) -> bool:
    try:
        _, iters_str, salt_b64, dk_b64 = stored.split("$")
        iters = int(iters_str)
        salt  = base64.b64decode(salt_b64)
        dk    = base64.b64decode(dk_b64)
    except Exception:
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iters)
    return secrets.compare_digest(candidate, dk)

def init_app(app):
    login_manager.login_view = "auth.login"
    login_manager.init_app(app)
    app.register_blueprint(auth_bp)
