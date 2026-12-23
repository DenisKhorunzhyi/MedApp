import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv('APP_NAME', 'MedScope')
    database_url: str = os.getenv('DATABASE_URL', 'postgresql+psycopg://medscope:medscope@db:5432/medscope')
    jwt_secret: str = os.getenv('JWT_SECRET', 'change-this-secret')
    access_token_minutes: int = int(os.getenv('ACCESS_TOKEN_MINUTES', '30'))
    refresh_token_days: int = int(os.getenv('REFRESH_TOKEN_DAYS', '14'))
    storage_dir: str = os.getenv('STORAGE_DIR', './storage')
    max_upload_mb: int = int(os.getenv('MAX_UPLOAD_MB', '15'))
    cors_origins: tuple[str, ...] = tuple(x.strip() for x in os.getenv('CORS_ORIGINS', 'http://localhost:8080,http://localhost:5173').split(',') if x.strip())

settings = Settings()
