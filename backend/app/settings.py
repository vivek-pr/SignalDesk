from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "SignalDesk"
    environment: str = "dev"

    database_url: str = Field(
        default="postgresql+psycopg://signaldesk:signaldesk@localhost:5432/signaldesk",
        alias="DATABASE_URL",
    )

    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_base_url: str | None = Field(default=None, alias="OPENAI_BASE_URL")
    openai_chat_model: str = Field(default="gpt-4o-mini", alias="OPENAI_CHAT_MODEL")
    openai_embed_model: str = Field(default="text-embedding-3-large", alias="OPENAI_EMBED_MODEL")
    openai_timeout_seconds: int = Field(default=30, alias="OPENAI_TIMEOUT_SECONDS")

    rag_top_k: int = Field(default=8, alias="RAG_TOP_K")

    jira_base_url: str = Field(default="", alias="JIRA_BASE_URL")
    jira_email: str = Field(default="", alias="JIRA_EMAIL")
    jira_api_token: str = Field(default="", alias="JIRA_API_TOKEN")
    jira_pat: str = Field(default="", alias="JIRA_PAT")
    jira_jql: str = Field(default="project = XYZ ORDER BY updated DESC", alias="JIRA_JQL")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
