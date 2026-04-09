import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import pytest

@pytest.fixture
def client(tmp_path):
    from config import TestConfig
    TestConfig.DATABASE = str(tmp_path / "test.db")
    from app import create_app
    app = create_app(TestConfig)
    with app.test_client() as c:
        yield c

def test_login_page_renders(client):
    r = client.get("/login")
    assert r.status_code == 200

def test_dashboard_redirects_unauthenticated(client):
    r = client.get("/dashboard/1", follow_redirects=False)
    assert r.status_code in (302, 401)
