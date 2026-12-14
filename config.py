
import os
from pathlib import Path
from dotenv import load_dotenv

# Project root directory
BASE_DIR = Path(__file__).resolve().parent

# Load environment variables from .env
load_dotenv(BASE_DIR / ".env")


class Config:
    # Flask development secret.
    # Set a strong SECRET_KEY in .env before deployment.
    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "development-only-change-before-deployment"
    )

    # SQLite database location
    DATABASE_PATH = Path(
        os.getenv(
            "DATABASE_PATH",
            str(BASE_DIR / "data" / "roadwatch.db")
        )
    )

    # JSON response configuration
    JSON_SORT_KEYS = False

    # Maximum uploaded request size: 8 MB.
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024
