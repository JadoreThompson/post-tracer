import logging
import os
import sys

from dotenv import load_dotenv
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
SRC_FOLDER = Path(__file__).resolve().parent

load_dotenv(PROJECT_ROOT / ".env")

# Data
DATA_DIR = Path(os.environ.get("DATA_DIR", PROJECT_ROOT / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Database
DATABASE_URL = (
    os.environ.get(
        "DATABASE_URL",
    )
    or f"sqlite+aiosqlite:///{(DATA_DIR / 'app.db').as_posix()}"
)

# Ensemble Data API
ENSEMBLE_DATA_API_KEY = os.environ.get("ENSEMBLE_DATA_API_KEY")

# TikTok provider: "ensembledata" (paid API) or "scraper" (public video page)
TIKTOK_PROVIDER = os.environ.get("TIKTOK_PROVIDER", "ensembledata").lower()

# Logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

handler = logging.StreamHandler(sys.stdout)
logger.addHandler(handler)

del logger
del handler
