import logging
import os
from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

ENV_FILE_PATH = str(Path(__file__).resolve().parents[1] / ".env")
logger.info(f"Loading environment file from `{ENV_FILE_PATH}`")



class Settings(BaseSettings):

    model_config = SettingsConfigDict(env_file=ENV_FILE_PATH, extra="ignore", env_file_encoding="utf-8")
    # --- Gemini ---
    GOOGLE_API_KEY: SecretStr | None = Field(default=None, description="The API key for the Gemini API.")
    MODEL_ID: str = Field(default="gemini-2.5-flash", description="Name of the Google Model to use for the Gemini API.")
    ORCHESTRATOR_ENABLE_OFFLINE_FALLBACK: bool = Field(
        default=True,
        description="When true, use a deterministic local task plan if LLM/network calls fail.",
    )
    MCP_ENABLE_LOCAL_FALLBACK: bool = Field(
        default=True,
        description="When true, workers can use local mock tool outputs if MCP transport is unavailable.",
    )
    SRE_SAMPLE_SCENARIO: str = Field(
        default="bad_deploy",
        description="Default local sample scenario used by tool fallbacks.",
    )

    # Server settings
    server_name: str = Field(default="Nova Research MCP Server", description="The name of the server")
    server_version: str = Field(default="0.1.0", description="The version of the server")
    log_level: int = Field(default=logging.INFO, alias="LOG_LEVEL", description="The log level")
    log_level_dependencies: int = Field(
        default=logging.WARNING, alias="LOG_LEVEL_DEPENDENCIES", description="The log level for dependencies"
    )

    # Opik Monitoring Configuration
    opik_api_key: SecretStr | None = Field(
        default=None, alias="OPIK_API_KEY", description="The API key to authenticate with Opik"
    )
    opik_workspace: str | None = Field(
        default=None,
        alias="OPIK_WORKSPACE",
        description="The Opik workspace name. If not set, the default workspace will be used.",
    )
    opik_project_name: str = Field(default="sre_guardian", alias="OPIK_PROJECT_NAME", description="Opik's project name")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
