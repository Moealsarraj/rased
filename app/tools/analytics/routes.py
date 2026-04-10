"""Flask Blueprint — all Rased routes."""
import io
import json
from datetime import datetime
from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, jsonify, send_file, current_app)
from flask_login import login_required, current_user

bp = Blueprint("analytics", __name__)

# ── Dashboard ─────────────────────────────────────────────────────────────────

@bp.route("/")
@login_required
def index():
    from app.db import get_db
    db      = get_db()
    clients = db.execute("SELECT * FROM clients ORDER BY name").fetchall()
    if clients:
        return redirect(url_for("analytics.dashboard", client_id=clients[0]["id"]))
    return render_template("dashboard.html", clients=[], client=None,
                           overview={}, trend=[], top_posts=[], platform="all",
                           accounts=[], since=None, until=None)

@bp.route("/dashboard/<int:client_id>")
@login_required
def dashboard(client_id):
    from app.db import get_db
    from app.tools.analytics.engine import get_overview, get_top_posts, get_engagement_trend
    db      = get_db()
    clients = db.execute("SELECT * FROM clients ORDER BY name").fetchall()
    client  = db.execute("SELECT * FROM clients WHERE id=?", (client_id,)).fetchone()
    if not client:
        return redirect(url_for("analytics.index"))

    platform = request.args.get("platform", "all") or "all"
    since    = request.args.get("since")
    until    = request.args.get("until")
    plat_arg = None if platform == "all" else platform

    overview  = get_overview(db, client_id, plat_arg, since, until)
    top_posts = get_top_posts(db, client_id, limit=20,
                              platform=plat_arg, since=since, until=until)
    trend     = get_engagement_trend(db, client_id, plat_arg, since, until)
    accounts  = db.execute(
        "SELECT id, platform, handle, last_sync_at FROM social_accounts WHERE client_id=?",
        (client_id,)
    ).fetchall()

    return render_template("dashboard.html",
        clients=clients, client=client,
        overview=overview, top_posts=top_posts,
        trend=trend, platform=platform,
        accounts=accounts, since=since, until=until,
    )

# ── Clients CRUD ──────────────────────────────────────────────────────────────

@bp.route("/clients/new", methods=["GET", "POST"])
@login_required
def new_client():
    from app.db import get_db
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Client name is required")
            return render_template("client_form.html", client=None)
        db = get_db()
        db.execute("INSERT INTO clients (name, notes, logo_url) VALUES (?, ?, ?)",
                   (name, request.form.get("notes", ""),
                    request.form.get("logo_url", "")))
        db.commit()
        return redirect(url_for("analytics.index"))
    return render_template("client_form.html", client=None)

@bp.route("/clients/<int:client_id>/edit", methods=["GET", "POST"])
@login_required
def edit_client(client_id):
    from app.db import get_db
    db     = get_db()
    client = db.execute("SELECT * FROM clients WHERE id=?", (client_id,)).fetchone()
    if not client:
        return redirect(url_for("analytics.index"))
    if request.method == "POST":
        db.execute("UPDATE clients SET name=?, notes=?, logo_url=? WHERE id=?",
                   (request.form.get("name"), request.form.get("notes", ""),
                    request.form.get("logo_url", ""), client_id))
        db.commit()
        return redirect(url_for("analytics.dashboard", client_id=client_id))
    return render_template("client_form.html", client=client)

# ── Social Accounts ───────────────────────────────────────────────────────────

@bp.route("/clients/<int:client_id>/accounts/connect", methods=["GET", "POST"])
@login_required
def connect_account(client_id):
    from app.db import get_db
    from app.core.crypto import encrypt
    db = get_db()
    if request.method == "POST":
        platform = request.form.get("platform", "")
        token    = request.form.get("access_token", "").strip()
        if not token:
            flash("Access token is required")
            return render_template("setup.html", client_id=client_id)
        aes_key = current_app.config.get("AES_KEY", b"")
        try:
            if platform == "instagram":
                from app.connectors.instagram import InstagramConnector
                conn = InstagramConnector(token)
            else:
                from app.connectors.tiktok import TikTokConnector
                conn = TikTokConnector(token)
            if not conn.validate_token():
                flash("Token validation failed — check the token and try again")
                return render_template("setup.html", client_id=client_id)
            info          = conn.get_account_info()
            encrypted_tok = encrypt(token, aes_key) if aes_key else token
            cur = db.execute(
                """INSERT OR REPLACE INTO social_accounts
                   (client_id, platform, handle, account_id, access_token)
                   VALUES (?, ?, ?, ?, ?)""",
                (client_id, platform,
                 info.get("username", ""), info.get("id", ""), encrypted_tok)
            )
            new_account_id = cur.lastrowid
            db.commit()
            from app.core.scheduler import _add_job
            try:
                _add_job(current_app._get_current_object(), new_account_id)
            except Exception:
                pass  # scheduler may not be running in test/dev without APScheduler
            flash(f"Connected {platform} account @{info.get('username', '')}")
        except Exception as exc:
            flash(f"Connection failed: {exc}")
        return redirect(url_for("analytics.dashboard", client_id=client_id))
    return render_template("setup.html", client_id=client_id)

# ── Manual Sync ───────────────────────────────────────────────────────────────

@bp.route("/accounts/<int:account_id>/sync", methods=["POST"])
@login_required
def manual_sync(account_id):
    from app.core.scheduler import sync_account
    try:
        sync_account(account_id)
        flash("Sync complete")
    except Exception as exc:
        flash(f"Sync failed: {exc}")
    ref = request.referrer or url_for("analytics.index")
    return redirect(ref)

# ── API Keys ──────────────────────────────────────────────────────────────────

@bp.route("/clients/<int:client_id>/apikeys", methods=["GET", "POST"])
@login_required
def api_keys(client_id):
    from app.db import get_db
    from app.core.crypto import encrypt
    db = get_db()
    if request.method == "POST":
        provider = request.form.get("provider", "").strip()
        key_val  = request.form.get("key", "").strip()
        if provider and key_val:
            aes_key = current_app.config.get("AES_KEY", b"")
            enc     = encrypt(key_val, aes_key) if aes_key else key_val
            db.execute(
                """INSERT INTO api_keys (client_id, provider, key)
                   VALUES (?, ?, ?)
                   ON CONFLICT(client_id, provider) DO UPDATE SET key=excluded.key""",
                (client_id, provider, enc)
            )
            db.commit()
            flash(f"{provider} API key saved")
        return redirect(url_for("analytics.api_keys", client_id=client_id))
    keys   = db.execute(
        "SELECT id, provider, created_at FROM api_keys WHERE client_id=?",
        (client_id,)
    ).fetchall()
    client = db.execute("SELECT * FROM clients WHERE id=?", (client_id,)).fetchone()
    return render_template("api_keys.html", client=client, keys=keys)

@bp.route("/clients/<int:client_id>/apikeys/<int:key_id>/delete", methods=["POST"])
@login_required
def delete_api_key(client_id, key_id):
    from app.db import get_db
    db = get_db()
    db.execute("DELETE FROM api_keys WHERE id=? AND client_id=?", (key_id, client_id))
    db.commit()
    return redirect(url_for("analytics.api_keys", client_id=client_id))

# ── Re-analyze post (premium) ─────────────────────────────────────────────────

@bp.route("/posts/<int:post_id>/analyze", methods=["POST"])
@login_required
def reanalyze_post(post_id):
    from app.db import get_db
    from app.core.analysis import analyze_post
    from app.core.crypto import decrypt
    db       = get_db()
    post_row = db.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
    if not post_row:
        return jsonify({"error": "not found"}), 404

    account   = db.execute(
        "SELECT client_id FROM social_accounts WHERE id=?",
        (post_row["account_id"],)
    ).fetchone()
    client_id = account["client_id"] if account else None

    api_key_row = None
    if client_id:
        aes_key = current_app.config.get("AES_KEY", b"")
        key_row = db.execute(
            "SELECT provider, key FROM api_keys WHERE client_id=? ORDER BY id LIMIT 1",
            (client_id,)
        ).fetchone()
        if key_row:
            try:
                plain_key   = decrypt(key_row["key"], aes_key) if aes_key else key_row["key"]
                api_key_row = {"provider": key_row["provider"], "key": plain_key}
            except Exception:
                pass

    metrics = db.execute(
        "SELECT * FROM post_metrics WHERE post_id=? ORDER BY id DESC LIMIT 1",
        (post_id,)
    ).fetchone()
    post_dict = {
        "caption":       post_row["caption"] or "",
        "media_url":     post_row["media_url"] or "",
        "thumbnail_url": post_row["thumbnail_url"] or "",
        "posted_at":     post_row["posted_at"] or "",
        "likes":    metrics["likes"]    if metrics else 0,
        "comments": metrics["comments"] if metrics else 0,
        "saves":    metrics["saves"]    if metrics else 0,
        "shares":   metrics["shares"]   if metrics else 0,
        "reach":    metrics["reach"]    if metrics else 0,
    }
    result = analyze_post(post_dict, api_key_row)
    d      = result.to_db_dict()
    db.execute(
        """INSERT INTO post_analysis
           (post_id, tier, provider, color_palette, brightness, contrast,
            composition_notes, caption_sentiment, caption_length, hashtag_count,
            emoji_count, has_cta, audio_type, audio_energy, visual_summary, why_it_worked)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(post_id) DO UPDATE SET
             tier=excluded.tier, provider=excluded.provider,
             color_palette=excluded.color_palette, brightness=excluded.brightness,
             contrast=excluded.contrast, composition_notes=excluded.composition_notes,
             caption_sentiment=excluded.caption_sentiment,
             caption_length=excluded.caption_length,
             hashtag_count=excluded.hashtag_count, emoji_count=excluded.emoji_count,
             has_cta=excluded.has_cta, visual_summary=excluded.visual_summary,
             why_it_worked=excluded.why_it_worked, analyzed_at=datetime('now')""",
        (post_id, d["tier"], d["provider"], d["color_palette"], d["brightness"],
         d["contrast"], d["composition_notes"], d["caption_sentiment"],
         d["caption_length"], d["hashtag_count"], d["emoji_count"], d["has_cta"],
         d["audio_type"], d["audio_energy"], d["visual_summary"], d["why_it_worked"])
    )
    db.commit()
    return jsonify({"status": "ok", "tier": result.tier})

# ── Exports ───────────────────────────────────────────────────────────────────

@bp.route("/clients/<int:client_id>/export/<fmt>")
@login_required
def export(client_id, fmt):
    from app.db import get_db
    from app.tools.analytics.engine import get_top_posts
    from app.core.exports import export_csv, export_json, export_excel, export_pdf
    db      = get_db()
    client  = db.execute("SELECT * FROM clients WHERE id=?", (client_id,)).fetchone()
    since   = request.args.get("since")
    until   = request.args.get("until")
    platform = request.args.get("platform")
    posts   = get_top_posts(db, client_id, limit=200,
                            platform=platform, since=since, until=until)
    name    = client["name"] if client else "Client"
    ts      = datetime.utcnow().strftime("%Y%m%d")

    dispatch = {
        "csv":   (export_csv,   f"rased_{ts}.csv",   "text/csv"),
        "json":  (export_json,  f"rased_{ts}.json",  "application/json"),
        "excel": (export_excel, f"rased_{ts}.xlsx",
                  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        "pdf":   (export_pdf,   f"rased_{ts}.pdf",   "application/pdf"),
    }
    if fmt not in dispatch:
        return jsonify({"error": "unsupported format"}), 400

    fn, filename, mime = dispatch[fmt]
    if fmt == "pdf":
        data = fn(posts, client_name=name)
    else:
        data = fn(posts)
    return send_file(io.BytesIO(data), as_attachment=True,
                     download_name=filename, mimetype=mime)

# ── Setup guided flow ─────────────────────────────────────────────────────────

@bp.route("/setup/<int:client_id>/<platform>/<int:step_num>")
@login_required
def setup_guide(client_id, platform, step_num):
    return render_template("setup.html", client_id=client_id,
                           platform=platform, step=step_num)

# ── CLI command ───────────────────────────────────────────────────────────────

def register_cli(app):
    @app.cli.command("init-admin")
    def init_admin():
        """Create the single admin account interactively."""
        import click
        from app.db import get_db
        from app.core.auth import hash_password
        username = click.prompt("Admin username")
        password = click.prompt("Admin password",
                                hide_input=True, confirmation_prompt=True)
        db = get_db()
        db.execute("DELETE FROM admin")
        db.execute("INSERT INTO admin (username, password_hash) VALUES (?, ?)",
                   (username, hash_password(password)))
        db.commit()
        click.echo(f"Admin '{username}' created.")
