# config.py
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    secret_key: str = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    steam_api_key: str = os.environ.get("STEAM_API_KEY", "")
    session_cookie: str = "session"
    session_max_age: int = 60 * 60 * 24 * 30  # 30 дней в секундах


settings = Settings()
