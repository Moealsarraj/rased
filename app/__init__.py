from flask import Flask, g
from config import DevConfig
from flask_wtf.csrf import CSRFProtect

_csrf = CSRFProtect()

def create_app(config=None):
    app = Flask(__name__, template_folder="tools/analytics/templates",
                static_folder="static")
    app.config.from_object(config or DevConfig)
    _csrf.init_app(app)

    from app.db import init_db
    with app.app_context():
        init_db()

    from app.tools.analytics.routes import bp, register_cli
    app.register_blueprint(bp)
    register_cli(app)

    from app.core import auth as _auth_module
    _auth_module.init_app(app)

    if not app.config.get("TESTING"):
        from app.core.scheduler import init_scheduler
        init_scheduler(app)

    @app.teardown_appcontext
    def close_db(exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    return app
