from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "BazarNet API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://bazarnet:bazarnet_dev@postgres:5432/bazarnet"
    redis_url: str = "redis://redis:6379/0"
    cors_origins: str = "http://localhost:3000"
    jwt_secret_key: str = "CHANGE-ME-IN-PRODUCTION-USE-A-LONG-RANDOM-SECRET"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = Field(default=30, ge=5, le=1440)
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def validate_production_secrets(self) -> None:
        if self.environment.lower() == "production" and (len(self.jwt_secret_key) < 32 or self.jwt_secret_key.startswith("CHANGE-ME")):
            raise ValueError("A strong JWT_SECRET_KEY of at least 32 characters is required in production.")

@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_production_secrets()
    return settings
