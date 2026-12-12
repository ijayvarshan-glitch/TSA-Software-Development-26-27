import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

APP_NAME = os.getenv("APP_NAME", "RECALL")
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:8081,http://127.0.0.1:8081",
    ).split(",")
    if origin.strip()
]

MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", "20971520"))
MAX_PDF_PAGES = int(os.getenv("MAX_PDF_PAGES", "200"))

STORAGE_DIR = BACKEND_DIR / "storage"
DOCUMENTS_DIR = STORAGE_DIR / "documents"
DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
