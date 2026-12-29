"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime settings for the Verdicta backend API.

    Values are read from process environment variables first, falling back to
    the local ``.env`` file during development.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Verdicta API"
    environment: str = "development"
    database_url: str = (
        "postgresql+psycopg://verdicta:verdicta_dev_password@localhost:5432/verdicta"
    )
    # Better Auth (Next.js BFF) issues asymmetric JWTs; FastAPI only verifies them.
    better_auth_url: str = "http://localhost:3000"
    better_auth_jwks_url: str = "http://localhost:3000/api/auth/jwks"
    cors_origins: list[str] = ["http://localhost:3000"]
    storage_dir: str = "./storage"
    llm_api_key: str = ""
    llm_model: str = "gemini-2.5-flash"


settings = Settings()