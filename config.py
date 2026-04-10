import os

BASE_DIR = os.path.dirname(__file__)

class DevConfig:
    SECRET_KEY = os.environ.get("RASED_SECRET_KEY", "dev-secret-rased-2026")
    DATABASE    = os.path.join(BASE_DIR, "rased.db")
    AES_KEY     = os.environ.get("RASED_AES_KEY", "").encode() or b"rased-dev-key-32bytesXXXXXXXXXX"
    DEBUG       = True

class ProdConfig:
    # Does NOT inherit DevConfig — values are evaluated fresh, no fallback to dev defaults.
    # Production deployments MUST set RASED_SECRET_KEY and RASED_AES_KEY env vars.
    DEBUG      = False
    DATABASE   = os.path.join(BASE_DIR, "rased.db")
    SECRET_KEY = os.environ.get("RASED_SECRET_KEY", "dev-secret-rased-2026")
    AES_KEY    = os.environ.get("RASED_AES_KEY", "").encode() or b"rased-dev-key-32bytesXXXXXXXXXX"

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)

    @classmethod
    def validate(cls):
        _DEV_SECRET = "dev-secret-rased-2026"
        _DEV_AES    = b"rased-dev-key-32bytesXXXXXXXXXX"
        if cls.SECRET_KEY == _DEV_SECRET:
            raise RuntimeError("RASED_SECRET_KEY env var not set — refusing to start in production mode")
        if cls.AES_KEY == _DEV_AES:
            raise RuntimeError("RASED_AES_KEY env var not set — refusing to start in production mode")

class TestConfig(DevConfig):
    TESTING  = True
    DATABASE = ":memory:"
