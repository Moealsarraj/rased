import os
from pathlib import Path

# Load .env before app factory reads os.environ
_env_path = Path(__file__).parent / ".env"
if _env_path.exists():
    from dotenv import load_dotenv
    load_dotenv(_env_path, override=False)  # override=False: real env vars win

from app import create_app
app = create_app()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5006, debug=app.config.get("DEBUG", False))
