"""APScheduler background sync jobs."""
import json
import logging
from apscheduler.schedulers.background import BackgroundScheduler

logger = logging.getLogger(__name__)

_scheduler = None

def init_scheduler(app):
    """Start APScheduler attached to the Flask app context."""
    global _scheduler
    if _scheduler and _scheduler.running:
        return
    _scheduler = BackgroundScheduler(daemon=True)
    with app.app_context():
        _schedule_all_accounts(app)
    _scheduler.start()
    logger.info("[scheduler] APScheduler started")

def _schedule_all_accounts(app):
    from app.db import get_db
    accounts = get_db().execute("SELECT id FROM social_accounts").fetchall()
    for acc in accounts:
        _add_job(app, acc["id"])

def _add_job(app, account_id: int, hours: int = 1):
    from apscheduler.triggers.interval import IntervalTrigger
    job_id = f"sync_{account_id}"
    if _scheduler.get_job(job_id):
        return
    _scheduler.add_job(
        func             = _run_sync,
        trigger          = IntervalTrigger(hours=hours),
        id               = job_id,
        args             = [app, account_id],
        replace_existing = True,
    )

def _run_sync(app, account_id: int):
    with app.app_context():
        sync_account(account_id)

def _make_connector(platform: str, token: str):
    if platform == "instagram":
        from app.connectors.instagram import InstagramConnector
        return InstagramConnector(token)
    from app.connectors.tiktok import TikTokConnector
    return TikTokConnector(token)

def sync_account(account_id: int, db_path: str | None = None):
    """Sync one account: fetch posts, compute metrics, run Tier 1 analysis, store results."""
    from app.db import get_db
    from app.core.scoring import compute_score, compute_engagement_rate
    from app.core.analysis import analyze_post

    db = get_db(db_path) if db_path else get_db()

    acc = db.execute(
        "SELECT * FROM social_accounts WHERE id=?", (account_id,)
    ).fetchone()
    if not acc:
        if db_path:
            db.close()
        return

    log_row = db.execute(
        "INSERT INTO sync_logs (account_id) VALUES (?) RETURNING id", (account_id,)
    ).fetchone()
    log_id = log_row["id"]
    db.commit()

    try:
        # Decrypt token if AES key is available via Flask context
        token = acc["access_token"]
        try:
            import flask
            aes_key = flask.current_app.config.get("AES_KEY", b"")
            if aes_key:
                from app.core.crypto import decrypt
                token = decrypt(token, aes_key)
        except RuntimeError:
            pass  # No Flask context (test mode with plain token)

        connector = _make_connector(acc["platform"], token)
        posts     = connector.get_posts(limit=50)

        client = db.execute(
            """SELECT c.score_weights FROM clients c
               JOIN social_accounts sa ON sa.client_id = c.id
               WHERE sa.id = ?""",
            (account_id,)
        ).fetchone()
        weights = json.loads(client["score_weights"]) if client and client["score_weights"] else {}

        saved = 0
        for p in posts:
            try:
                row = db.execute(
                    """INSERT OR IGNORE INTO posts
                       (account_id, platform_post_id, media_type, caption,
                        media_url, thumbnail_url, posted_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (account_id, p.platform_post_id, p.media_type, p.caption,
                     p.media_url, p.thumbnail_url, p.posted_at),
                )
                if row.lastrowid:
                    post_id = row.lastrowid
                else:
                    existing = db.execute(
                        "SELECT id FROM posts WHERE account_id=? AND platform_post_id=?",
                        (account_id, p.platform_post_id)
                    ).fetchone()
                    post_id = existing["id"]

                er    = compute_engagement_rate(p.metrics)
                score = compute_score(p.metrics, weights)
                db.execute(
                    """INSERT INTO post_metrics
                       (post_id, likes, comments, shares, saves, reach,
                        impressions, engagement_rate, composite_score)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (post_id,
                     p.metrics.get("likes", 0),    p.metrics.get("comments", 0),
                     p.metrics.get("shares", 0),   p.metrics.get("saves", 0),
                     p.metrics.get("reach", 0),    p.metrics.get("impressions", 0),
                     er, score),
                )

                if not db.execute(
                    "SELECT id FROM post_analysis WHERE post_id=?", (post_id,)
                ).fetchone():
                    post_dict = {
                        "caption":       p.caption,
                        "media_url":     p.media_url,
                        "thumbnail_url": p.thumbnail_url,
                        "posted_at":     p.posted_at,
                        **p.metrics,
                    }
                    analysis = analyze_post(post_dict, None)
                    d        = analysis.to_db_dict()
                    db.execute(
                        """INSERT OR IGNORE INTO post_analysis
                           (post_id, tier, provider, color_palette, brightness, contrast,
                            composition_notes, caption_sentiment, caption_length,
                            hashtag_count, emoji_count, has_cta, audio_type, audio_energy,
                            visual_summary, why_it_worked)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (post_id, d["tier"], d["provider"], d["color_palette"],
                         d["brightness"], d["contrast"], d["composition_notes"],
                         d["caption_sentiment"], d["caption_length"],
                         d["hashtag_count"], d["emoji_count"], d["has_cta"],
                         d["audio_type"], d["audio_energy"],
                         d["visual_summary"], d["why_it_worked"]),
                    )
                saved += 1
            except Exception as exc:
                logger.warning("[sync] post %s failed: %s", p.platform_post_id, exc)

        db.execute(
            """UPDATE sync_logs
               SET finished_at=datetime('now'), posts_fetched=?, status='done'
               WHERE id=?""",
            (saved, log_id)
        )
        db.execute(
            "UPDATE social_accounts SET last_sync_at=datetime('now') WHERE id=?",
            (account_id,)
        )
        db.commit()
        logger.info("[sync] account %d: %d posts synced", account_id, saved)

    except Exception as exc:
        db.execute(
            """UPDATE sync_logs
               SET finished_at=datetime('now'), status='error', error=?
               WHERE id=?""",
            (str(exc), log_id)
        )
        db.commit()
        logger.error("[sync] account %d failed: %s", account_id, exc)
    finally:
        if db_path:
            db.close()
