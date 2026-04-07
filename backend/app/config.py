"""Application settings and CORS configuration."""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """App settings loaded from env."""

    app_name: str = "MediaRec API"
    debug: bool = False

    class Config:
        env_prefix = "MEDIAREC_"


settings = Settings()

# CORS origins for local frontend
CORS_ORIGINS = [
    "http://localhost:5173",  # Vite default
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
]
