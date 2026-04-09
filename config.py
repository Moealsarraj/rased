import os

BASE_DIR = os.path.dirname(__file__)

class DevConfig:
    SECRET_KEY = os.environ.get("RASED_SECRET_KEY", "dev-secret-rased-2026")
    DATABASE    = os.path.join(BASE_DIR, "rased.db")
    AES_KEY     = os.environ.get("RASED_AES_KEY", "").encode() or b"rased-dev-key-32bytesXXXXXXXXXX"
    DEBUG       = True

class ProdConfig(DevConfig):
    DEBUG = False
    SECRET_KEY = os.environ.get("RASED_SECRET_KEY", "")
    AES_KEY    = os.environ.get("RASED_AES_KEY", "").encode()

class TestConfig(DevConfig):
    TESTING  = True
    DATABASE = ":memory:"
