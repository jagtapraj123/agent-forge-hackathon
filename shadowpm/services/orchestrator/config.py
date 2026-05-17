"""Orchestrator environment settings."""

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from target_app import CUSTOMER_APP_DIR, DEFAULT_STAGING_URL, DEFAULT_TARGET_REPO_URL, REPO_ROOT

SHADOWPM_ENV_FILE = REPO_ROOT / "shadowpm" / ".env"


class OrchestratorSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(SHADOWPM_ENV_FILE) if SHADOWPM_ENV_FILE.is_file() else None,
        extra="ignore",
        populate_by_name=True,
    )

    target_staging_url: str = Field(
        default=DEFAULT_STAGING_URL,
        validation_alias="TARGET_STAGING_URL",
    )
    target_repo_url: str = Field(
        default=DEFAULT_TARGET_REPO_URL,
        validation_alias="TARGET_REPO_URL",
    )
    customer_app_path: str = Field(
        default=str(CUSTOMER_APP_DIR),
        validation_alias="CUSTOMER_APP_PATH",
    )
    target_test_account_email: str = Field(
        default="", validation_alias="TARGET_TEST_ACCOUNT_EMAIL"
    )
    target_test_account_password: str = Field(
        default="", validation_alias="TARGET_TEST_ACCOUNT_PASSWORD"
    )
    agentfield_server: str = Field(
        default="http://localhost:8080",
        validation_alias="AGENTFIELD_SERVER",
    )
    triage_dedupe_enabled: bool = Field(
        default=False, validation_alias="TRIAGE_DEDUPE_ENABLED"
    )
    triage_dedupe_threshold: float = Field(
        default=0.88, validation_alias="TRIAGE_DEDUPE_THRESHOLD"
    )
    github_token: str = Field(default="", validation_alias="GITHUB_TOKEN")
    github_default_branch: str = Field(default="main", validation_alias="GITHUB_DEFAULT_BRANCH")
    # When false (default), patch notifies with a compare URL only — no push or GitHub API PR.
    github_push_pr: bool = Field(default=False, validation_alias="GITHUB_PUSH_PR")
    # Visible Chromium during repro (Slack pipeline, run_repro_sample, etc.)
    repro_headed: bool = Field(default=False, validation_alias="REPRO_HEADED")
    # Slow down headed runs so steps are easy to follow (ms between actions)
    repro_slow_mo_ms: int = Field(default=400, validation_alias="REPRO_SLOW_MO_MS")
    # Keep the browser open after repro so you can see the final state
    repro_headed_pause_ms: int = Field(
        default=8000, validation_alias="REPRO_HEADED_PAUSE_MS"
    )
    qoder_personal_access_token: str = Field(
        default="",
        validation_alias=AliasChoices(
            "QODER_PERSONAL_ACCESS_TOKEN",
            "QODER_API_KEY",
        ),
    )
    qoder_cli_bin: str = Field(default="qodercli", validation_alias="QODER_CLI_BIN")
    qoder_model: str = Field(default="auto", validation_alias="QODER_MODEL")
    qoder_max_turns: int = Field(default=12, validation_alias="QODER_MAX_TURNS")

    @field_validator(
        "target_staging_url",
        "target_repo_url",
        "customer_app_path",
        mode="before",
    )
    @classmethod
    def empty_str_uses_default(cls, value: object) -> object:
        if value == "" or value is None:
            return None  # let Field(default=...) apply
        return value

    @field_validator(
        "github_token",
        "github_default_branch",
        "qoder_personal_access_token",
        "qoder_cli_bin",
        "qoder_model",
        mode="before",
    )
    @classmethod
    def empty_optional_str(cls, value: object) -> str:
        if value is None:
            return ""
        return str(value)
