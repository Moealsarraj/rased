import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from unittest.mock import patch, MagicMock

def test_sync_account_writes_sync_log(tmp_path):
    db_path = str(tmp_path / "rased.db")
    from app.db import init_db, get_db
    init_db(db_path)
    con = get_db(db_path)
    con.execute("INSERT INTO clients (name, score_weights) VALUES ('Acme', '{}')")
    con.execute("""INSERT INTO social_accounts
        (client_id, platform, handle, account_id, access_token)
        VALUES (1, 'instagram', '@test', 'acc1', 'token')""")
    con.commit()

    from app.core.scheduler import sync_account
    mock_connector = MagicMock()
    mock_connector.get_posts.return_value = []

    with patch("app.core.scheduler._make_connector", return_value=mock_connector):
        sync_account(account_id=1, db_path=db_path)

    log = con.execute(
        "SELECT status FROM sync_logs ORDER BY id DESC LIMIT 1"
    ).fetchone()
    con.close()
    assert log is not None
    assert log["status"] == "done"
