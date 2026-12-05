"""
Project Prism — Central Configuration

Uses pydantic-settings to load config from environment variables / .env file.
"""

import json
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent


class GroqSettings(BaseSettings):
    """Groq LLM provider settings."""

    model_config = SettingsConfigDict(env_prefix="GROQ_")

    api_key: str = Field(default="", description="Groq API key")
    model: str = Field(
        default="llama-3.3-70b-versatile",
        description="Groq model identifier",
    )
    temperature: float = Field(default=0.3, description="LLM temperature")
    max_tokens: int = Field(default=4096, description="Max tokens per response")


class ChromaSettings(BaseSettings):
    """ChromaDB vector store settings."""

    model_config = SettingsConfigDict(env_prefix="CHROMA_")

    persist_dir: str = Field(
        default="./data/chroma_db",
        description="ChromaDB persistence directory",
    )
    collection_name: str = Field(
        default="Project Prism_reviews",
        description="Default collection name",
    )


class ScrapingSettings(BaseSettings):
    """Scraping layer settings."""

    model_config = SettingsConfigDict(env_prefix="SCRAPING_")

    rate_limit: float = Field(
        default=2.0, description="Seconds between requests per source"
    )
    max_retries: int = Field(default=3, description="Max retry attempts per request")
    timeout: int = Field(default=30, description="Request timeout in seconds")
    respect_robots: bool = Field(default=True, description="Respect robots.txt")
    user_agent: str = Field(
        default="Project Prism/1.0 (Research Bot)",
        description="HTTP User-Agent string",
    )
    api_key: str = Field(
        default="", 
        validation_alias="SCRAPERAPI_KEY",
        description="ScraperAPI Key to bypass datacenter blocks"
    )


class RedditSettings(BaseSettings):
    """Reddit API settings."""

    model_config = SettingsConfigDict(env_prefix="REDDIT_")

    client_id: str = Field(default="", description="Reddit app client ID")
    client_secret: str = Field(default="", description="Reddit app client secret")
    user_agent: str = Field(default="Project Prism/1.0", description="Reddit user agent")


class Settings(BaseSettings):
    """Master settings — aggregates all sub-settings."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Sub-configurations
    groq: GroqSettings = Field(default_factory=GroqSettings)
    chroma: ChromaSettings = Field(default_factory=ChromaSettings)
    scraping: ScrapingSettings = Field(default_factory=ScrapingSettings)
    reddit: RedditSettings = Field(default_factory=RedditSettings)

    # General - Mosaic Wellness Brand Categories
    # mm_ = Man Matters, bw_ = Be Bodywise, lj_ = Little Joys, rl_ = Root Labs
    default_categories: List[str] = Field(
        default=[
            # Man Matters (Men)
            "mm_hair",
            "mm_beard", 
            "mm_nutrition",
            "mm_performance",
            # Be Bodywise (Women)
            "bw_hair",
            "bw_face",
            "bw_health",
            # Little Joys (Kids)
            "lj_kids",
            # Root Labs (Ayurvedic)
            "rl_ayurveda",
        ],
        description="Default Mosaic Wellness brand categories to analyze",
    )
    output_dir: str = Field(default="./output", description="Output directory")
    log_level: str = Field(default="INFO", description="Logging level")

    @field_validator("default_categories", mode="before")
    @classmethod
    def parse_categories(cls, v):
        """Handle comma-separated string from .env (e.g. 'hair_loss,acne')."""
        if isinstance(v, str):
            # Try JSON first, fall back to comma-separated
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return parsed
            except (json.JSONDecodeError, TypeError):
                pass
            return [x.strip() for x in v.split(",") if x.strip()]
        return v


# Singleton
settings = Settings()
