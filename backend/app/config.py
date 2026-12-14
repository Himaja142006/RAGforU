import os
from pathlib import Path

from dotenv import load_dotenv

# Locate the backend folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from backend/.env
load_dotenv(BASE_DIR / ".env")

# Read Gemini API key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Check whether the API key exists
if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY is missing. Please configure it in the .env file."
    )
# Temporary document storage
TEMP_UPLOAD_DIR = BASE_DIR / "temp_uploads"

# ChromaDB persistent storage
CHROMA_DB_DIR = Path(
    os.getenv("CHROMA_DB_PATH", BASE_DIR / "chroma_db")
)

# Create storage directories if they don't exist
TEMP_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_DB_DIR.mkdir(parents=True, exist_ok=True)

# Gemini model configuration

EMBEDDING_MODEL = "gemini-embedding-001"

GENERATION_MODEL = "gemini-3.5-flash-lite"

# Anonymous session configuration
SESSION_SECRET = os.getenv("SESSION_SECRET")

if not SESSION_SECRET:
    raise ValueError(
        "SESSION_SECRET is missing. Please configure it in the .env file."
    )

# Frontend origins allowed to access the backend
FRONTEND_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:3000"
    ).split(",")
    if origin.strip()
]