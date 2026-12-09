
import os
from pathlib import Path

from dotenv import load_dotenv

# Locate the project's root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from the root .env file
load_dotenv(BASE_DIR / ".env")


def get_required_env(name: str) -> str:
    """Read a required environment variable."""
    value = os.getenv(name)

    if not value:
        raise ValueError(f"Missing required environment variable: {name}")

    return value


# Warehouse database configuration
WAREHOUSE_HOST = get_required_env("WAREHOUSE_HOST")
WAREHOUSE_PORT = int(os.getenv("WAREHOUSE_PORT", "5432"))
WAREHOUSE_DB = get_required_env("WAREHOUSE_DB")
WAREHOUSE_USER = get_required_env("WAREHOUSE_USER")
WAREHOUSE_PASSWORD = get_required_env("WAREHOUSE_PASSWORD")

# Official capstone source database configuration
OFFICIAL_SOURCE_HOST = get_required_env("OFFICIAL_SOURCE_HOST")
OFFICIAL_SOURCE_PORT = int(os.getenv("OFFICIAL_SOURCE_PORT", "5432"))
OFFICIAL_SOURCE_DB = get_required_env("OFFICIAL_SOURCE_DB")
OFFICIAL_SOURCE_USER = get_required_env("OFFICIAL_SOURCE_USER")
OFFICIAL_SOURCE_PASSWORD = get_required_env("OFFICIAL_SOURCE_PASSWORD")