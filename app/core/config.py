# app/core/config.py
from pydantic_settings import BaseSettings
from pydantic import ConfigDict

# --- Class Settings: untuk membaca dan mengatur konfigurasi dari environment (.env) ---
class Settings(BaseSettings):

    DATABASE_URL: str = "sqlite+aiosqlite:///./app.db"
    OPENAI_API_KEY: str
    OPENAI_API_URL: str 
    OPENAI_MODEL: str 
    USE_MOCK_OPENAI: bool = True
    BASE_URL: str

    # Mengarahkan Pydantic untuk membaca variabel dari file .env
    model_config = ConfigDict(env_file=".env")

# --- Inisialisasi global settings ---
settings = Settings()

# --- Variabel global untuk akses cepat di modul lain ---
OPENAI_API_KEY = settings.OPENAI_API_KEY
OPENAI_API_URL = settings.OPENAI_API_URL
OPENAI_MODEL = settings.OPENAI_MODEL
BASE_URL = settings.BASE_URL
USE_MOCK = settings.USE_MOCK_OPENAI
