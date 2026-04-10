"""PIL-based visual analysis: color palette, brightness, contrast, composition."""
import io
import logging
import statistics
import requests
from PIL import Image, ImageStat

logger = logging.getLogger(__name__)

def analyze_image(img_bytes: bytes) -> dict:
    """Analyze raw image bytes. Returns analysis dict."""
    try:
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        return _run_analysis(img)
    except Exception as exc:
        logger.warning("[visual] analyze_image failed: %s", exc)
        return _empty()

def analyze_image_url(url: str | None) -> dict:
    """Fetch image from URL and analyze it. Returns analysis dict."""
    if not url:
        return _empty()
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        return analyze_image(r.content)
    except Exception as exc:
        logger.warning("[visual] analyze_image_url(%s) failed: %s", url, exc)
        return _empty()

def _run_analysis(img: Image.Image) -> dict:
    stat  = ImageStat.Stat(img)
    means = stat.mean          # [R, G, B]
    stdvs = stat.stddev        # channel std deviations

    brightness = sum(means) / 3.0
    contrast   = statistics.mean(stdvs)

    # Dominant color palette: 5 colors via quantize
    palette_img = img.quantize(colors=5).convert("RGB")
    # Extract RGB tuples from the image using numpy-like approach
    import numpy as np
    palette_array = np.array(palette_img)
    palette_list = [[int(v) for v in c] for c in palette_array.reshape(-1, 3)]
    # Deduplicate while preserving order
    seen     = []
    deduped  = []
    for c in palette_list:
        key = tuple(c)
        if key not in seen:
            seen.append(key)
            deduped.append(c)
            if len(deduped) == 5:
                break

    w, h = img.size
    ratio_note = _aspect_note(w, h)
    warmth = "warm" if means[0] > means[2] else "cool"

    return {
        "color_palette":     deduped,
        "brightness":        round(brightness, 2),
        "contrast":          round(contrast, 2),
        "composition_notes": f"{ratio_note}; {warmth} tones",
    }

def _aspect_note(w: int, h: int) -> str:
    ratio = w / h if h else 1
    if abs(ratio - 1.0) < 0.1:
        return "square format"
    if ratio > 1.5:
        return "landscape format"
    if ratio < 0.7:
        return "portrait/vertical format"
    return "near-square format"

def _empty() -> dict:
    return {"color_palette": [], "brightness": 0.0,
            "contrast": 0.0, "composition_notes": ""}
