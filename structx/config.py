"""Configuration."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    anthropic_api_key: str = ""
    extraction_model: str = "claude-sonnet-4-5-20250929"
    max_retries: int = 3
    host: str = "0.0.0.0"
    port: int = 8002

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
