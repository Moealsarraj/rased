from flask import Flask, g
from config import DevConfig

def create_app(config=None):
    app = Flask(__name__, template_folder="tools/analytics/templates",
                static_folder="static")
    app.config.from_object(config or DevConfig)

    from app.db import init_db
    with app.app_context():
        init_db()

    @app.teardown_appcontext
    def close_db(exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    return app
