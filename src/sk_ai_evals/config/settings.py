"""The eval profile per stage: target, mode, judge model, sample size, thresholds, budget."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import ClassVar, Literal, Self

from pydantic import Field, SecretStr, model_validator

from sk_ai_evals.config.base import AppSettings, env_file
from sk_ai_evals.llm.client import LlmConfig


class Settings(AppSettings):
    target_url: str = "http://127.0.0.1:12100"
    eval_mode: Literal["recorded", "live"] = "recorded"
    dataset: Path = Path("datasets/rag-golden.jsonl")
    recorded_dir: Path = Path("datasets/recorded")
    sample_size: int = Field(default=0, ge=0, description="0 = every case")
    min_pass_rate: float = Field(default=0.8, ge=0, le=1)
    min_citation_rate: float = Field(default=0.9, ge=0, le=1)
    min_judge_score: float = Field(default=3.5, ge=1, le=5)
    budget_usd: float = Field(default=2.0, ge=0)
    judge_provider: Literal["anthropic", "bedrock"] = "anthropic"
    judge_model: str = "claude-opus-5-5"
    judge_effort: Literal["low", "medium", "high", "xhigh", "max"] = "medium"
    judge_mode: Literal["live", "recorded", "record"] = "recorded"
    judge_cassette_dir: Path = Path("tests/cassettes")
    judge_cassette: str = "judge"
    aws_region: str = "eu-north-1"
    anthropic_api_key: SecretStr | None = None

    SECRET_FIELDS: ClassVar[tuple[str, ...]] = ("anthropic_api_key",)

    @model_validator(mode="after")
    def _invariants(self) -> Self:
        if (
            self.is_deployed
            and self.eval_mode == "live"
            and not self.target_url.startswith("https://")
        ):
            raise ValueError(f"TARGET_URL must be https in {self.app_env}")
        if self.app_env == "ci" and (self.eval_mode != "recorded" or self.judge_mode != "recorded"):
            raise ValueError(
                "ci evals replay recorded answers and verdicts (no spend, same result every run)"
            )
        return self

    def require_secrets(self) -> None:
        if (
            self.judge_mode == "live"
            and self.judge_provider == "anthropic"
            and self.anthropic_api_key is None
        ):
            raise RuntimeError(f"{self.app_env}: a live judge needs ANTHROPIC_API_KEY")

    @property
    def judge(self) -> LlmConfig:
        return LlmConfig(
            model=self.judge_model,
            effort=self.judge_effort,
            max_tokens=4000,
            provider=self.judge_provider,
            mode=self.judge_mode,
            cassette_dir=self.judge_cassette_dir,
            cassette=self.judge_cassette,
            aws_region=self.aws_region,
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(_env_file=env_file(os.environ.get("APP_ENV", "local")))  # type: ignore[call-arg]
