import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Database Config
DB_PATH = os.getenv("DB_PATH", "news.db")
DB_DIR = os.path.dirname(os.path.abspath(__file__))
FULL_DB_PATH = os.path.join(DB_DIR, DB_PATH)

# AI Config
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:9b")
AI_PROCESS_INTERVAL = int(os.getenv("AI_PROCESS_INTERVAL", "10"))
AI_BATCH_SIZE = int(os.getenv("AI_BATCH_SIZE", "5"))

# Scraper Intervals (Seconds)
FETCH_INTERVAL_CLS = int(os.getenv("FETCH_INTERVAL_CLS", "20"))
FETCH_INTERVAL_EM = int(os.getenv("FETCH_INTERVAL_EM", "45"))
FETCH_INTERVAL_CNINFO = int(os.getenv("FETCH_INTERVAL_CNINFO", "180"))

# Logging
LOG_FILE = os.getenv("LOG_FILE", "system.log")
