"""Application configuration loaded from environment / .env file."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Groq LLM
    # NOTE: the assignment named `gemma2-9b-it`, but Groq has since decommissioned
    # that model (returns HTTP 400 model_decommissioned). We default to the
    # assignment's sanctioned alternative, which supports tool calling.
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # Database (SQLite by default; swap for Postgres/MySQL via env)
    database_url: str = "sqlite:///./hcp_crm.db"

    # CORS
    frontend_origin: str = "http://localhost:5173"


settings = Settings()
