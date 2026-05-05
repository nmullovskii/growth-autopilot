from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost/growth_autopilot"
    redis_url: str = "redis://localhost:6379"
    secret_key: str = "change-me-in-production-use-32-chars-min"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    meta_app_id: str = ""
    meta_app_secret: str = ""
    meta_redirect_uri: str = "http://localhost:8000/api/channel-connections/meta/callback"
    meta_graph_api_version: str = "v21.0"
    sendgrid_api_key: str = ""
    openai_api_key: str = ""
    openai_reasoning_model: str = "gpt-5"
    openai_reasoning_effort: str = "medium"
    openai_creative_model: str = "gpt-5"
    openai_creative_effort: str = "medium"
    openai_image_model: str = "gpt-image-1"
    otel_exporter_endpoint: str = "http://otel-collector:4317"
    environment: str = "development"

    class Config:
        env_file = ".env"


settings = Settings()
