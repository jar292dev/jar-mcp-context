import os

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="JAR_MCP_CONTEXT_",
        extra="ignore",
    )

    home: str = Field(default="~/.jar-mcp-context")
    host: str = Field(default="127.0.0.1")
    port: int = Field(default=8765)

    @field_validator("home", mode="before")
    @classmethod
    def expand_home(cls, v: str) -> str:
        return os.path.normpath(os.path.expanduser(v))


def load_settings() -> Settings:
    return Settings()
