from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    azure_devops_org_url: str = ""
    azure_devops_project: str = ""
    azure_devops_pat: str = ""
    azure_devops_api_version: str = "7.1"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    monitoring_enabled: bool = True
    polling_interval_seconds: int = 60
    auto_heal_enabled: bool = False
    max_recovery_attempts: int = 2
    frontend_origin: str = "http://localhost:5173"
    demo_mode: bool = False
    azure_devops_webhook_secret: str = ""
    azure_devops_webhook_header: str = "X-AzureDevOps-Webhook-Secret"


@lru_cache
def get_settings() -> Settings:
    return Settings()
