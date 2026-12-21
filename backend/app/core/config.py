from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Verdicta API"
    environment: str = "development"
    database_url: str = (
        "postgresql+psycopg://verdicta:verdicta_dev_password@localhost:5432/verdicta"
    )
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60
    cors_origins: list[str] = ["http://localhost:3000"]
    storage_dir: str = "./storage"
    llm_api_key: str = ""
    llm_model: str = ""


settings = Settings()
