from dotenv import load_dotenv
from pathlib import Path
import os



load_dotenv()


def _require(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Environment variable {name} is not set (check .env)")
    return value



FTP_USER = _require("FTP_USER")
FTP_PASSWORD = _require("FTP_PASSWORD")

MODULE_PATH = Path(_require("MODULE_FILE")).expanduser().resolve()
MODULE_NAME = MODULE_PATH.name

REMOTE_DIR = _require("REMOTE_DIRECTORY")


BASE_DIR = Path(__file__).parent

TEMPLATES_DIR = BASE_DIR / "templates"
RESULT_DIR = BASE_DIR / "result_tables"
LOG_DIR = BASE_DIR / "logs"

FTP_USER_TEMPLATE = "ftp_user.txt"
UNDO_FTP_USER_TEMPLATE = "undo_ftp_user.txt"

DEFAULT_WORKERS = 8
