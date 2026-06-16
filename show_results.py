# -*- coding: utf-8 -*-
import sys, json
sys.stdout.reconfigure(encoding='utf-8')

from wsgi import app
from app.db import get_db
from app.tools.analytics.engine import get_top_posts, get_overview, get_engagement_trend

with app.app_context():
    db = get_db()

    print("=" * 70)
    print("RASED | Client: Horizon Cafe (@horizoncafe / Instagram)")
    print("=" * 70)

    ov = get_overview(db, client_id=1)
    print()
    print("OVERVIEW CARDS")
    print(f"  Avg Engagement Rate : {ov['avg_engagement_rate']}%")
    print(f"  Best Reach          : {ov['best_reach']:,}")
    print(f"  Best Saves          : {ov['best_saves']:,}")
    print(f"  Best Comments       : {ov['best_comments']:,}")
    print(f"  Avg Composite Score : {ov['avg_score']}")
    print(f"  Total Posts         : {ov['total_posts']}")

    trend = get_engagement_trend(db, client_id=1)
    print()
    print("ENGAGEMENT TREND (by post date)")
    for t in trend:
        bar = "#" * int(t['avg_score'] * 50)
        print(f"  {t['day']}  score={t['avg_score']}  er={t['avg_er']}%  {bar}")

    posts = get_top_posts(db, client_id=1, limit=8)
    print()
    print("TOP POSTS RANKED BY COMPOSITE SCORE")
    for i, p in enumerate(posts, 1):
        why = p.get('why_it_worked') or {}
        if isinstance(why, str):
            try: why = json.loads(why)
            except: why = {}
        print()
        print(f"  #{i}  [{p['media_type'].upper()}]  score={p['composite_score']}  er={p['engagement_rate']}%")
        print(f"      Caption : {(p['caption'] or '')[:80]}")
        print(f"      Metrics : likes={p['likes']:,}  comments={p['comments']:,}  saves={p['saves']:,}  shares={p['shares']:,}  reach={p['reach']:,}")
        print(f"      Signals : sentiment={p['caption_sentiment']}  hashtags={p['hashtag_count']}  CTA={'Yes' if p['has_cta'] else 'No'}")
        palette = p.get('color_palette') or []
        if palette:
            swatches = "  ".join(f"rgb{tuple(c)}" for c in palette[:3])
            print(f"      Colors  : {swatches}")
        if why:
            print("      Why it worked:")
            for k, v in list(why.items())[:4]:
                print(f"        * {k}: {v}")
        vs = p.get('visual_summary')
        if vs:
            print(f"      Visual  : {vs[:100]}")

    print()
    print("AI KEY STATUS")
    keys = db.execute("SELECT provider, created_at FROM api_keys WHERE client_id=1").fetchall()
    for k in keys:
        print(f"  {k['provider']}  (saved {k['created_at']})")

    print()
    print("POST ANALYSIS TIERS")
    rows = db.execute("""
        SELECT p.id, p.media_type, pa.tier, pa.provider, pa.visual_summary
        FROM posts p JOIN post_analysis pa ON pa.post_id=p.id
        ORDER BY p.id
    """).fetchall()
    for r in rows:
        tier_badge = "[PREMIUM]" if r['tier'] == 'premium' else "[free]   "
        vs = (r['visual_summary'] or '')[:70]
        print(f"  Post {r['id']} {tier_badge}  via {r['provider']}  |  {vs}")
