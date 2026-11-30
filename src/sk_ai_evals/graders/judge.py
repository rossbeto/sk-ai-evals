"""The model-as-judge: a versioned rubric, a structured verdict (``messages.parse`` into a Pydantic model)."""

from __future__ import annotations

from functools import cache
from pathlib import Path
from typing import Any

import anthropic
from pydantic import BaseModel, Field

from sk_ai_evals.dataset import Case
from sk_ai_evals.graders.base import Grade
from sk_ai_evals.llm.client import LlmConfig, Usage, check_stop, usage_of
from sk_ai_evals.target import TargetAnswer

RUBRIC = "judge.v1"


class Verdict(BaseModel):
    score: int = Field(ge=1, le=5)
    faithful: bool
    reasoning: str


@cache
def rubric() -> str:
    return (Path(__file__).resolve().parents[1] / "prompts" / f"{RUBRIC}.md").read_text(
        encoding="utf-8"
    )


def prompt_for(case: Case, answer: TargetAnswer) -> str:
    passages = (
        "\n".join(f"- [{c.get('title', '?')}] {c.get('cited_text', '')}" for c in answer.citations)
        or "(none)"
    )
    facts = (
        "\n".join(f"- {f}" for f in case.expected_facts) or "(none: the documents do not answer it)"
    )
    return (
        f"<question>{case.question}</question>\n<answer>{answer.text}</answer>\n"
        f"<cited_passages>\n{passages}\n</cited_passages>\n<expected_facts>\n{facts}\n</expected_facts>"
    )


class Judge:
    def __init__(self, client: anthropic.Anthropic, config: LlmConfig, *, min_score: float) -> None:
        self.client, self.config, self.min_score = client, config, min_score
        self.spent_usd = 0.0

    def grade(self, case: Case, answer: TargetAnswer) -> Grade:
        options: dict[str, Any] = {
            "model": self.config.model_id,
            "max_tokens": self.config.max_tokens,
            "output_config": {"effort": self.config.effort},
            "thinking": {"type": "adaptive"},
        }
        response = self.client.messages.parse(
            **options,
            system=rubric(),
            messages=[{"role": "user", "content": prompt_for(case, answer)}],
            output_format=Verdict,
        )
        check_stop(response)
        usage: Usage = usage_of(response, purpose="judge")
        self.spent_usd += usage.cost_usd
        verdict = response.parsed_output
        if verdict is None:
            return Grade("judge", False, 1.0, "no verdict")
        passed = verdict.score >= self.min_score and verdict.faithful
        return Grade("judge", passed, float(verdict.score), verdict.reasoning)
