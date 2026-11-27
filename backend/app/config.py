import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    PROJECT_NAME: str = "SmartDine"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # JWT & Auth
    SECRET_KEY: str = "smartdine-super-secret-jwt-key-change-in-production-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
    
    # Database (MySQL 8 Default, SQLite fallback supported)
    DATABASE_URL: str = "sqlite:///./smartdine.db"
    
    # Server & Paths
    BASE_URL: str = "http://localhost:8000"
    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    QR_DIR: str = str(BASE_DIR / "generated_qr")

    def model_post_init(self, __context):
        # Ensure absolute paths rooted at backend
        if not os.path.isabs(self.UPLOAD_DIR):
            self.UPLOAD_DIR = str((BASE_DIR / self.UPLOAD_DIR).resolve())
        if not os.path.isabs(self.QR_DIR):
            self.QR_DIR = str((BASE_DIR / self.QR_DIR).resolve())
    
    # Currency and Taxes (Default INR for India)
    DEFAULT_CURRENCY: str = "INR"
    DEFAULT_CURRENCY_SYMBOL: str = "₹"
    DEFAULT_GST_PERCENT: float = 5.0
    DEFAULT_SERVICE_CHARGE_PERCENT: float = 2.5
    
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        extra="allow"
    )

settings = Settings()

# Ensure critical directories exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.join(settings.UPLOAD_DIR, "menu"), exist_ok=True)
os.makedirs(settings.QR_DIR, exist_ok=True)
