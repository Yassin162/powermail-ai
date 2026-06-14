from functools import lru_cache

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    env: str = Field(default="development", alias="POWERMAIL_ENV")
    groq_api_key: str | None = Field(default=None, alias="GROQ_API_KEY")
    groq_model: str = Field(default="llama-3.3-70b-versatile", alias="GROQ_MODEL")
    strict_llm: bool = Field(default=False, alias="POWERMAIL_STRICT_LLM")
    default_tone: str = Field(default="warm, concise, professional", alias="POWERMAIL_DEFAULT_TONE")

    google_client_secret_file: str = Field(
        default="credentials/client_secret.json", alias="GOOGLE_CLIENT_SECRET_FILE"
    )
    google_token_file: str = Field(default="credentials/token.json", alias="GOOGLE_TOKEN_FILE")


@lru_cache
def get_settings() -> Settings:
    return Settings()
