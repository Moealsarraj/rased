import os, sys, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def test_init_db_creates_all_tables(tmp_path):
    db_path = str(tmp_path / "test.db")
    from app.db import init_db, get_db
    init_db(db_path)
    con = get_db(db_path)
    cur = con.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cur.fetchall()}
    con.close()
    expected = {"admin","clients","social_accounts","posts",
                "post_metrics","post_analysis","sync_logs","api_keys"}
    assert expected.issubset(tables)
