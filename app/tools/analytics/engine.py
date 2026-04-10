"""Analytics DB queries: ranking, aggregation, trend queries."""
import json
import sqlite3

def get_top_posts(db: sqlite3.Connection, client_id: int,
                  limit: int = 10, platform: str | None = None,
                  since: str | None = None, until: str | None = None) -> list[dict]:
    """Return top posts by composite_score for a client."""
    params = [client_id]
    filters = ["sa.client_id = ?"]
    if platform:
        filters.append("sa.platform = ?")
        params.append(platform)
    if since:
        filters.append("p.posted_at >= ?")
        params.append(since)
    if until:
        filters.append("p.posted_at <= ?")
        params.append(until)
    where = " AND ".join(filters)

    sql = f"""
        SELECT p.id, p.platform_post_id, p.media_type, p.caption,
               p.media_url, p.thumbnail_url, p.posted_at,
               sa.platform,
               pm.likes, pm.comments, pm.saves, pm.shares, pm.reach,
               pm.impressions, pm.engagement_rate, pm.composite_score,
               pa.color_palette, pa.brightness, pa.caption_sentiment,
               pa.hashtag_count, pa.emoji_count, pa.has_cta,
               pa.visual_summary, pa.why_it_worked, pa.composition_notes
        FROM posts p
        JOIN social_accounts sa ON sa.id = p.account_id
        JOIN (
            SELECT * FROM post_metrics
            WHERE id IN (SELECT MAX(id) FROM post_metrics GROUP BY post_id)
        ) pm ON pm.post_id = p.id
        LEFT JOIN post_analysis pa ON pa.post_id = p.id
        WHERE {where}
        ORDER BY pm.composite_score DESC
        LIMIT ?
    """
    params.append(limit)
    rows = db.execute(sql, params).fetchall()
    return [_row_to_dict(r) for r in rows]

def get_overview(db: sqlite3.Connection, client_id: int,
                 platform: str | None = None,
                 since: str | None = None, until: str | None = None) -> dict:
    """Aggregate stats for a client dashboard overview."""
    params = [client_id]
    filters = ["sa.client_id = ?"]
    if platform:
        filters.append("sa.platform = ?")
        params.append(platform)
    if since:
        filters.append("p.posted_at >= ?")
        params.append(since)
    if until:
        filters.append("p.posted_at <= ?")
        params.append(until)
    where = " AND ".join(filters)

    sql = f"""
        SELECT COUNT(p.id)              AS total_posts,
               AVG(pm.engagement_rate)  AS avg_engagement_rate,
               MAX(pm.reach)            AS best_reach,
               MAX(pm.saves)            AS best_saves,
               MAX(pm.comments)         AS best_comments,
               AVG(pm.composite_score)  AS avg_score
        FROM posts p
        JOIN social_accounts sa ON sa.id = p.account_id
        JOIN (
            SELECT * FROM post_metrics
            WHERE id IN (SELECT MAX(id) FROM post_metrics GROUP BY post_id)
        ) pm ON pm.post_id = p.id
        WHERE {where}
    """
    row = db.execute(sql, params).fetchone()
    return {
        "total_posts":         row["total_posts"]        or 0,
        "avg_engagement_rate": round(row["avg_engagement_rate"] or 0, 2),
        "best_reach":          row["best_reach"]         or 0,
        "best_saves":          row["best_saves"]         or 0,
        "best_comments":       row["best_comments"]      or 0,
        "avg_score":           round(row["avg_score"]    or 0, 4),
    }

def get_engagement_trend(db: sqlite3.Connection, client_id: int,
                         platform: str | None = None,
                         since: str | None = None, until: str | None = None) -> list[dict]:
    """Time series of avg composite_score grouped by date."""
    params = [client_id]
    filters = ["sa.client_id = ?"]
    if platform:
        filters.append("sa.platform = ?")
        params.append(platform)
    if since:
        filters.append("p.posted_at >= ?")
        params.append(since)
    if until:
        filters.append("p.posted_at <= ?")
        params.append(until)
    where = " AND ".join(filters)

    sql = f"""
        SELECT date(p.posted_at)         AS day,
               AVG(pm.composite_score)   AS avg_score,
               AVG(pm.engagement_rate)   AS avg_er
        FROM posts p
        JOIN social_accounts sa ON sa.id = p.account_id
        JOIN (
            SELECT * FROM post_metrics
            WHERE id IN (SELECT MAX(id) FROM post_metrics GROUP BY post_id)
        ) pm ON pm.post_id = p.id
        WHERE {where}
        GROUP BY day
        ORDER BY day
    """
    rows = db.execute(sql, params).fetchall()
    return [{"day": r["day"],
             "avg_score": round(r["avg_score"], 4),
             "avg_er":    round(r["avg_er"], 2)} for r in rows]

def _row_to_dict(row) -> dict:
    d = dict(row)
    for key in ("color_palette", "why_it_worked"):
        if d.get(key) and isinstance(d[key], str):
            try:
                d[key] = json.loads(d[key])
            except Exception:
                pass
    return d
