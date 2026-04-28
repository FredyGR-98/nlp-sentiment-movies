"""Configuracion centralizada y minima del proyecto."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# === RUTAS ===
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
INPUT_DIR = Path(os.getenv("INPUT_PDF_PATH", str(DATA_DIR / "input")))
OUTPUT_DIR = Path(os.getenv("OUTPUT_RESULTS_PATH", str(DATA_DIR / "output")))
PROCESSED_DIR = Path(os.getenv("PROCESSED_DATA_PATH", str(DATA_DIR / "processed")))
LOGS_DIR = BASE_DIR / "logs"

for dir_path in [INPUT_DIR, OUTPUT_DIR, PROCESSED_DIR, LOGS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# === OCR ===
TESSERACT_PATH = os.getenv(
    "TESSERACT_PATH",
    "C:\\Program Files\\Tesseract-OCR\\tesseract.exe",
)
POPPLER_PATH = os.getenv("POPPLER_PATH", "")
OCR_LANGUAGE = os.getenv("OCR_LANGUAGE", "eng")

# === NLP ===
SENTIMENT_THRESHOLD = float(os.getenv("SENTIMENT_THRESHOLD", "0.5"))

# === LOGGING ===
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = LOGS_DIR / Path(os.getenv("LOG_FILE", "app.log")).name

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "level": LOG_LEVEL,
            "formatter": "standard",
            "stream": "ext://sys.stdout",
        },
        "file": {
            "class": "logging.FileHandler",
            "level": LOG_LEVEL,
            "formatter": "standard",
            "filename": str(LOG_FILE),
        },
    },
    "root": {
        "level": LOG_LEVEL,
        "handlers": ["console", "file"],
    },
}
