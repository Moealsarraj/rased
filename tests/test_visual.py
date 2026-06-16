import sys, os, io
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from unittest.mock import patch, MagicMock

def _make_fake_image(rgb=(128, 100, 80)):
    from PIL import Image
    img = Image.new("RGB", (100, 100), color=rgb)
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf.read()

def test_analyze_image_returns_fields():
    from app.core.visual import analyze_image
    img_bytes = _make_fake_image()
    result = analyze_image(img_bytes)
    assert "color_palette" in result
    assert "brightness" in result
    assert "contrast" in result
    assert "composition_notes" in result
    assert isinstance(result["color_palette"], list)
    assert isinstance(result["brightness"], float)

def test_analyze_image_no_url_returns_defaults():
    from app.core.visual import analyze_image_url
    result = analyze_image_url(None)
    assert result["brightness"] == 0.0
    assert result["color_palette"] == []
