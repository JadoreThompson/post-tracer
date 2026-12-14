import logging
import os
import sys

from dotenv import load_dotenv
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
SRC_FOLDER = Path(__file__).resolve().parent

load_dotenv(PROJECT_ROOT / ".env")

# TikTok
TIKTOK_CLIENT_KEY = os.environ.get("TIKTOK_CLIENT_KEY")
TIKTOK_CLIENT_SECRET = os.environ.get("TIKTOK_CLIENT_SECRET")

# Data
DATA_DIR = Path(os.environ.get("DATA_DIR", PROJECT_ROOT / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Database
DATABASE_URL = (
    os.environ.get(
        "DATABASE_URL",
    )
    or f"sqlite+aiosqlite:///{(DATA_DIR / 'media_manager.db').as_posix()}"
)

# Ensemble Data API
ENSEMBLE_DATA_API_KEY = os.environ.get("ENSEMBLE_DATA_API_KEY")

# Analytics collection
ANALYTICS_COLLECTOR_ENABLED = os.environ.get(
    "ANALYTICS_COLLECTOR_ENABLED", "false"
).lower() in ("1", "true", "yes")
ANALYTICS_POLL_INTERVAL_SECONDS = float(
    os.environ.get("ANALYTICS_POLL_INTERVAL_SECONDS", "3600")
)


# Logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

handler = logging.StreamHandler(sys.stdout)
logger.addHandler(handler)

# aiokafka_logger = logging.getLogger("aiokafka")
# aiokafka_logger.setLevel(logging.WARNING)

# kafka_logger = logging.getLogger("kafka")
# kafka_logger.setLevel(logging.WARNING)

del logger
del handler
