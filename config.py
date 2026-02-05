"""Configuration management using pydantic-settings"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings"""
    
    # Database settings
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "homecare_nfc"
    
    # FastAPI settings
    SECRET_KEY: str = "change-this-secret-key-in-production"
    DEBUG: bool = True
    
    # CORS settings
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:8000"
    
    # Server URL for NTAG 424 DNA
    SERVER_URL: str = "http://localhost:8000"
    
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)
    
    @property
    def database_url(self) -> str:
        """Construct database URL"""
        return f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    @property
    def allowed_origins_list(self) -> list[str]:
        """Parse allowed origins as list"""
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]


# Global settings instance
settings = Settings()
