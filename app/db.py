import sqlite3
import os

_SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS admin (
    id            INTEGER PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS clients (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    logo_url      TEXT,
    notes         TEXT,
    score_weights TEXT NOT NULL DEFAULT '{"likes":1,"comments":3,"saves":5,"shares":4}',
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS social_accounts (
    id               INTEGER PRIMARY KEY,
    client_id        INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    platform         TEXT NOT NULL CHECK(platform IN ('instagram','tiktok')),
    handle           TEXT NOT NULL,
    account_id       TEXT NOT NULL,
    access_token     TEXT NOT NULL,
    token_expires_at TEXT,
    connected_at     TEXT NOT NULL DEFAULT (datetime('now')),
    last_sync_at     TEXT,
    UNIQUE(client_id, platform, account_id)
);

CREATE TABLE IF NOT EXISTS posts (
    id               INTEGER PRIMARY KEY,
    account_id       INTEGER NOT NULL REFERENCES social_accounts(id) ON DELETE CASCADE,
    platform_post_id TEXT NOT NULL,
    media_type       TEXT NOT NULL CHECK(media_type IN ('photo','video','reel','carousel')),
    caption          TEXT,
    media_url        TEXT,
    thumbnail_url    TEXT,
    posted_at        TEXT NOT NULL,
    raw_api_data     TEXT,
    UNIQUE(account_id, platform_post_id)
);

CREATE TABLE IF NOT EXISTS post_metrics (
    id               INTEGER PRIMARY KEY,
    post_id          INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    synced_at        TEXT NOT NULL DEFAULT (datetime('now')),
    likes            INTEGER NOT NULL DEFAULT 0,
    comments         INTEGER NOT NULL DEFAULT 0,
    shares           INTEGER NOT NULL DEFAULT 0,
    saves            INTEGER NOT NULL DEFAULT 0,
    reach            INTEGER NOT NULL DEFAULT 0,
    impressions      INTEGER NOT NULL DEFAULT 0,
    engagement_rate  REAL NOT NULL DEFAULT 0,
    composite_score  REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS post_analysis (
    id                 INTEGER PRIMARY KEY,
    post_id            INTEGER NOT NULL UNIQUE REFERENCES posts(id) ON DELETE CASCADE,
    analyzed_at        TEXT NOT NULL DEFAULT (datetime('now')),
    tier               TEXT NOT NULL DEFAULT 'free',
    provider           TEXT,
    color_palette      TEXT,
    brightness         REAL,
    contrast           REAL,
    composition_notes  TEXT,
    caption_sentiment  TEXT,
    caption_length     INTEGER,
    hashtag_count      INTEGER,
    emoji_count        INTEGER,
    has_cta            INTEGER,
    audio_type         TEXT,
    audio_energy       TEXT,
    visual_summary     TEXT,
    why_it_worked      TEXT
);

CREATE TABLE IF NOT EXISTS sync_logs (
    id            INTEGER PRIMARY KEY,
    account_id    INTEGER NOT NULL REFERENCES social_accounts(id) ON DELETE CASCADE,
    started_at    TEXT NOT NULL DEFAULT (datetime('now')),
    finished_at   TEXT,
    posts_fetched INTEGER DEFAULT 0,
    status        TEXT NOT NULL DEFAULT 'running',
    error         TEXT
);

CREATE TABLE IF NOT EXISTS api_keys (
    id         INTEGER PRIMARY KEY,
    client_id  INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    provider   TEXT NOT NULL,
    key        TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(client_id, provider)
);

-- Indexes for hot query paths
CREATE INDEX IF NOT EXISTS idx_posts_account     ON posts(account_id);
CREATE INDEX IF NOT EXISTS idx_posts_posted_at   ON posts(posted_at);
CREATE INDEX IF NOT EXISTS idx_metrics_post_id   ON post_metrics(post_id, id);
CREATE INDEX IF NOT EXISTS idx_accounts_client   ON social_accounts(client_id);
CREATE INDEX IF NOT EXISTS idx_analysis_post_id  ON post_analysis(post_id);
"""

def get_db(path=None):
    if path:
        con = sqlite3.connect(path)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        return con
    from flask import g, current_app
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

def init_db(path=None):
    if not path:
        from flask import current_app
        path = current_app.config["DATABASE"]
    con = sqlite3.connect(path)
    con.executescript(_SCHEMA)
    con.commit()
    con.close()
