import sys, os, io, json
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

_POSTS = [
    {"caption": "Post 1", "posted_at": "2026-04-10", "composite_score": 0.5,
     "engagement_rate": 5.0, "likes": 100, "comments": 10, "saves": 20,
     "shares": 5, "reach": 500, "platform": "instagram",
     "media_url": "", "why_it_worked": None},
]

def test_export_csv():
    from app.core.exports import export_csv
    result = export_csv(_POSTS)
    assert isinstance(result, bytes)
    assert b"caption" in result
    assert b"Post 1" in result

def test_export_json():
    from app.core.exports import export_json
    result = export_json(_POSTS)
    data = json.loads(result)
    assert isinstance(data, list)
    assert data[0]["caption"] == "Post 1"

def test_export_excel():
    from app.core.exports import export_excel
    result = export_excel(_POSTS)
    assert isinstance(result, bytes)
    assert result[:4] == b"PK\x03\x04"  # ZIP magic bytes (xlsx)

def test_export_pdf():
    from app.core.exports import export_pdf
    result = export_pdf(_POSTS, client_name="Acme Agency")
    assert isinstance(result, bytes)
    assert result[:4] == b"%PDF"
