import os


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./frontdesk.db")
HELP_REQUEST_TIMEOUT_MINUTES = int(os.getenv("HELP_REQUEST_TIMEOUT_MINUTES", "60"))
KB_FUZZY_MATCH_THRESHOLD = float(os.getenv("KB_FUZZY_MATCH_THRESHOLD", "0.45"))
