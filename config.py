import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    owner_id: int = int(os.getenv("OWNER_ID", "0") or 0)
    api_id: int = int(os.getenv("API_ID", "0") or 0)
    api_hash: str = os.getenv("API_HASH", "")
    encryption_key: str = os.getenv("SESSION_ENCRYPTION_KEY", "")
    database_path: str = os.getenv("DB_PATH", "data/koap.sqlite3")
    max_accounts: int = int(os.getenv("MAX_ACCOUNTS", "10"))
    silence_file: str = os.getenv("SILENCE_FILE", "assets/silence.ogg")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

settings = Settings()
