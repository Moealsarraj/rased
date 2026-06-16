"""
Startup script — runs before gunicorn on every deploy/restart.
Initialises schema, seeds demo data (if empty), creates demo admin (if absent).
Idempotent: safe to run on every cold start.
"""
import json
import os
import sys
from pathlib import Path

# Load .env for local dev (Render sets env vars directly)
_env = Path(__file__).parent / ".env"
if _env.exists():
    from dotenv import load_dotenv
    load_dotenv(_env, override=False)

from wsgi import app
from app.db import get_db, init_db
from app.core.auth import hash_password

DEMO_USER     = "demo"
DEMO_PASSWORD = "Demo2026!"

_PALETTES = [
    [[245,195,80],[180,120,40],[250,240,220],[90,50,20],[210,170,100]],
    [[180,90,30],[240,200,150],[100,60,20],[220,180,120],[60,30,10]],
    [[70,130,80],[200,230,210],[40,80,50],[150,200,160],[20,60,30]],
]
_WHY = [
    {"timing":"Posted 8am Tuesday — peak engagement window","visual":"Warm golden palette triggers comfort","caption":"Emoji + hashtags drove discovery","format":"Reel format boosted reach 3x"},
    {"timing":"Midday Thursday drop matched lunch browse spike","CTA":"Link in bio drove 4.2% click-through","visual":"High-contrast product shot stops scroll","hashtags":"3 niche + 1 broad hashtag mix"},
    {"storytelling":"Behind-the-scenes content builds trust","carousel":"Swipe mechanic drives saves (+240%)","authenticity":"Farm-to-cup narrative resonates with values","timing":"Wednesday 10am — optimal for B2C"},
    {"format":"Tutorial reels average 2.8x more saves","engagement":"Question CTA drove 310 comments (highest)","audio":"Trending pour-over ASMR audio","niche":"Deep niche hashtags drove qualified followers"},
    {"community":"Tag-a-friend doubled organic reach","product":"Lifestyle shot outperforms product-only","day":"Sunday posts get 22% higher save rate","caption":"Short relatable caption with single ask"},
    {"CTA":"Discount offer drove highest click-through","urgency":"Limited offer language boosted saves","format":"Reel algorithm favorability in summer","timing":"2pm Thursday — peak impulse buy window"},
    {"meme":"Relatable humor content gets shared 5x more","comments":"Open-ended prompt drove 280 comments","virality":"Low-effort engagement bait effective for reach","tone":"Casual tone matches audience energy"},
    {"authenticity":"Team faces build brand trust and loyalty","community":"Behind-scenes content highest save rate","emotion":"Human connection drives long-term followers","strategy":"Anchor content for new follower conversion"},
]
_SUMMARIES = [
    "Warm golden tones with centered latte art, soft bokeh background creates intimate morning atmosphere",
    "Rich brown palette, high-contrast coffee bag against white — clean product photography",
    "Natural earthy documentary style, authentic green coffee farm tones, wide environmental shot",
    "Dark dramatic pour-over close-up, steam wisps, shallow depth of field emphasises craft",
    "Muted sage and cream tones, lifestyle flat-lay composition, natural window light",
    "Deep navy with condensation-covered glass, cold color palette reinforces product promise",
    "Bright warm espresso steam against dark background, dramatic theatrical lighting",
    "Warm candid team photography, genuine smiles, cafe interior with natural light",
]
_POSTS = [
    ("reel",    "Golden hour latte art ☀️ Every morning starts with intention. ✨ #coffee #latteart #morningvibes #specialty #barista",
     "https://images.unsplash.com/photo-1495474472287-4d71bcdd2085?w=400",
     "https://images.unsplash.com/photo-1495474472287-4d71bcdd2085?w=200",
     4200,380,910,290,48000,"2026-04-05T08:00:00Z"),
    ("photo",   "New seasonal blend just dropped 🍂 Caramel + Ethiopian Yirgacheffe = perfection. Link in bio to order! #newblend #coffee #fall",
     "https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?w=400",
     "https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?w=200",
     3100,210,740,180,35000,"2026-04-03T12:00:00Z"),
    ("carousel","Behind the scenes: how we source our beans ☕🌍 Swipe to see the journey from farm to cup. #transparency #fairtrade #coffee",
     "https://images.unsplash.com/photo-1559056199-641a0ac8b55e?w=400",
     "https://images.unsplash.com/photo-1559056199-641a0ac8b55e?w=200",
     2800,195,630,220,31000,"2026-04-01T10:00:00Z"),
    ("reel",    "The perfect pour-over technique 🎥 Drop a ☕ if you want a full tutorial! #pourover #coffeetech #barista",
     "https://images.unsplash.com/photo-1507133750040-4a8f57021571?w=400",
     "https://images.unsplash.com/photo-1507133750040-4a8f57021571?w=200",
     2200,310,500,160,28000,"2026-03-30T18:00:00Z"),
    ("photo",   "Sunday slow-down 🌿 Our oat milk cortado — your weekend ritual. Tag a friend who needs this! #slowcoffee #oatmilk #weekend",
     "https://images.unsplash.com/photo-1534040385115-33dcb3acba5b?w=400",
     "https://images.unsplash.com/photo-1534040385115-33dcb3acba5b?w=200",
     1900,145,410,130,22000,"2026-03-28T09:00:00Z"),
    ("reel",    "Cold brew season is HERE 🧊 Click link in bio to get 15% off your first order! Limited offer. #coldbrew #summer #coffeetime",
     "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?w=400",
     "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?w=200",
     1600,98,350,105,19000,"2026-03-25T14:00:00Z"),
    ("photo",   "Espresso faces 😂 Share yours below! #espresso #coffeememes #coffeelover",
     "https://images.unsplash.com/photo-1596078843029-2ee3b4b90a5a?w=400",
     "https://images.unsplash.com/photo-1596078843029-2ee3b4b90a5a?w=200",
     1400,280,200,90,18000,"2026-03-22T11:00:00Z"),
    ("carousel","Meet our team! These are the humans behind every cup ❤️ #team #community #coffee #behindthescenes",
     "https://images.unsplash.com/photo-1521017432531-fbd92d768814?w=400",
     "https://images.unsplash.com/photo-1521017432531-fbd92d768814?w=200",
     1100,175,180,75,15000,"2026-03-20T16:00:00Z"),
]


def _seed_demo(db):
    weights = json.dumps({"likes":1,"comments":3,"saves":5,"shares":4})
    db.execute("INSERT INTO clients (id,name,notes,score_weights) VALUES (1,'Horizon Cafe','Specialty coffee brand — demo account',?)", (weights,))
    db.execute("""INSERT INTO social_accounts
        (id,client_id,platform,handle,account_id,access_token,last_sync_at)
        VALUES (1,1,'instagram','@horizoncafe','ig_12345','demo_token',datetime('now'))""")

    for i, (media_type,caption,media_url,thumb_url,likes,comments,saves,shares,reach,posted_at) in enumerate(_POSTS, 1):
        db.execute("""INSERT INTO posts (id,account_id,platform_post_id,media_type,caption,media_url,thumbnail_url,posted_at)
            VALUES (?,1,?,?,?,?,?,?)""",
            (i, f"ig_post_{i}", media_type, caption, media_url, thumb_url, posted_at))
        er    = (likes+comments+saves+shares)/reach*100
        score = (likes*1+comments*3+saves*5+shares*4)/reach
        db.execute("""INSERT INTO post_metrics (post_id,likes,comments,saves,shares,reach,impressions,engagement_rate,composite_score)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (i,likes,comments,saves,shares,reach,int(reach*1.3),round(er,2),round(score,4)))
        has_cta = 1 if any(t in caption.lower() for t in ["link in bio","tag","swipe","order","click","shop","get"]) else 0
        db.execute("""INSERT INTO post_analysis
            (post_id,tier,provider,color_palette,brightness,contrast,composition_notes,
             caption_sentiment,caption_length,hashtag_count,emoji_count,has_cta,visual_summary,why_it_worked)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (i,"free","groq",json.dumps(_PALETTES[i%3]),round(110+(i*9)%70,1),round(25+(i*5)%25,1),
             ["square format; warm tones","portrait/vertical format; warm tones","landscape format; cool tones"][i%3],
             "positive" if i<=5 else "neutral",
             len(caption),caption.count("#"),
             sum(1 for c in caption if ord(c)>0x2000),
             has_cta,_SUMMARIES[i-1],json.dumps(_WHY[i-1])))
    db.commit()
    print("[startup] Demo data seeded: 8 posts for Horizon Cafe (@horizoncafe)")


with app.app_context():
    # 1. Initialise schema
    init_db()
    db = get_db()

    # 2. Seed demo data only if DB is empty
    client = db.execute("SELECT id FROM clients LIMIT 1").fetchone()
    if not client:
        _seed_demo(db)
    else:
        print("[startup] Demo data already present — skipping seed")

    # 3. Create demo admin if absent
    admin = db.execute("SELECT id FROM admin LIMIT 1").fetchone()
    if not admin:
        db.execute("INSERT INTO admin (username,password_hash) VALUES (?,?)",
                   (DEMO_USER, hash_password(DEMO_PASSWORD)))
        db.commit()
        print(f"[startup] Admin created: {DEMO_USER} / {DEMO_PASSWORD}")
    else:
        print("[startup] Admin already exists — skipping")

print("[startup] Ready.")
