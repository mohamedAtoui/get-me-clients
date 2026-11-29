"""Configuration management using pydantic-settings."""

import os
from decimal import Decimal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _load_streamlit_secrets():
    """Load secrets from Streamlit Cloud if available."""
    try:
        import streamlit as st

        if hasattr(st, "secrets") and len(st.secrets) > 0:
            for key in ["GOOGLE_MAPS_API_KEY", "DEEPSEEK_API_KEY", "APP_PASSWORD"]:
                try:
                    if key in st.secrets:
                        os.environ[key] = str(st.secrets[key])
                except Exception:
                    pass
    except Exception:
        pass


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Google Maps API
    google_maps_api_key: str = ""
    gmaps_requests_per_minute: int = Field(default=50, gt=0)
    gmaps_search_price_per_1000: Decimal | None = Field(default=None, ge=0)
    gmaps_details_price_per_1000: Decimal | None = Field(default=None, ge=0)

    # DeepSeek API
    deepseek_api_key: str = ""
    deepseek_model: str = "deepseek-chat"
    deepseek_base_url: str = "https://api.deepseek.com"

    # API Settings
    api_host: str = "127.0.0.1"
    api_port: int = 8000

    # App Authentication
    app_password: str = "changeme"


def get_settings() -> Settings:
    """Get settings instance."""
    _load_streamlit_secrets()
    return Settings()
