"""Centralised application settings loaded from environment variables."""

from functools import lru_cache
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All runtime configuration. Read once at startup, treat as immutable."""

    # Application
    app_name: str = "competitor-intel-api"
    environment: str = "development"
    log_level: str = "INFO"
    port: int = 8000

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Supabase
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    supabase_jwt_secret: Optional[str] = None

    # Instagram
    instagram_username: Optional[str] = None
    instagram_password: Optional[str] = None

    # LLM provider — "groq" | "anthropic" | "gemini"; auto-detected if empty
    llm_provider: Optional[str] = None
    groq_api_key: Optional[str] = None
    # Anthropic
    anthropic_api_key: Optional[str] = None
    # Google Gemini — used for vision + embeddings in Stage E
    gemini_api_key: Optional[str] = None
    gemini_text_model:      str = "gemini-1.5-flash"
    gemini_vision_model:    str = "gemini-1.5-flash"
    gemini_embedding_model: str = "models/text-embedding-004"  # 768-dim
    gemini_embedding_dim:   int = 768

    # Pgvector column width — used to right-pad shorter embeddings.  The
    # ``viral_posts.embedding`` and ``viral_posts.visual_embedding`` columns
    # are vector(1536).  Set this lower only if you change the column width.
    pgvector_dim: int = 1536

    # Rate limiting
    rate_limit_per_minute: int = 60

    # Scraping
    hashtag_posts_limit: int = 50
    brand_posts_limit: int = 20
    scrape_min_delay: float = 2.0
    scrape_max_delay: float = 5.0
    cache_ttl_hours: int = 24
    user_scrape_cooldown_hours: int = 24

    # Default hashtags per category
    default_hashtags_men: List[str] = Field(default_factory=lambda: [
        "mensfashionegypt", "streetwearegypt", "menfashionegypt",
        "menswearegypt", "egyptmensfashion",
    ])
    default_hashtags_women: List[str] = Field(default_factory=lambda: [
        "womensfashionegypt", "hijabfashionegypt", "hijabegypt",
        "egyptfashion", "fashionegypt",
    ])

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("cors_origins")
    @classmethod
    def _strip_origins(cls, v: str) -> str:
        return v.strip()

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def use_ai_insights(self) -> bool:
        return bool(self.groq_api_key or self.anthropic_api_key or self.gemini_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance. Use as FastAPI dependency or import directly."""
    return Settings()  # type: ignore[call-arg]
