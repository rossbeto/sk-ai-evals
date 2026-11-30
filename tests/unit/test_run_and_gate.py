"""The whole run on recorded answers + the recorded judge (through the real SDK): what `make eval` does in ci."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from sk_ai_evals import cli, gate, report
from sk_ai_evals.dataset import load
from sk_ai_evals.graders.judge import Judge, prompt_for, rubric
from sk_ai_evals.llm.client import LlmConfig, make_client
from sk_ai_evals.runner import run
from sk_ai_evals.target import HttpTarget, RecordedTarget

JUDGE = LlmConfig(mode="recorded", cassette_dir=Path("tests/cassettes"), cassette="judge")


def test_a_recorded_run_passes_the_gate() -> None:
    judge = Judge(make_client(JUDGE), JUDGE, min_score=3.5)
    results, summary = run(
        load(Path("datasets/rag-golden.jsonl")),
        RecordedTarget(Path("datasets/recorded")),
        judge,
        budget_usd=1.0,
    )
    assert summary.pass_rate == 1.0
    assert summary.judge_score == 5.0
    assert summary.spent_usd > 0
    failures = gate.check(
        summary.pass_rate,
        summary.citation_rate,
        summary.judge_score,
        gate.Thresholds(0.8, 0.9, 3.5),
    )
    assert failures == []
    assert "## Eval: PASS" in report.to_markdown(results, summary, failures)
    assert '"passed": true' in report.to_json(results, summary, failures)


def test_the_budget_stops_the_judge() -> None:
    judge = Judge(make_client(JUDGE), JUDGE, min_score=3.5)
    _, summary = run(
        load(Path("datasets/rag-golden.jsonl")),
        RecordedTarget(Path("datasets/recorded")),
        judge,
        budget_usd=0.0,
    )
    assert summary.judged == 0
    assert summary.judge_score is None


def test_gate_reasons() -> None:
    reasons = gate.check(0.5, 0.5, 2.0, gate.Thresholds(0.8, 0.9, 3.5))
    assert len(reasons) == 3


def test_judge_prompt() -> None:
    cases = load(Path("datasets/rag-golden.jsonl"))
    text = prompt_for(cases[3], RecordedTarget(Path("datasets/recorded")).ask("ceo-name", ""))
    assert "the documents do not answer it" in text
    assert rubric().startswith("You grade one answer")


def test_http_target() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"answer": "30 days", "citations": [{"title": "policy.md"}]}
        )

    answer = HttpTarget("http://t", transport=httpx.MockTransport(handler)).ask("id", "q")
    assert answer.citations[0]["title"] == "policy.md"


def test_cli_on_ci(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("APP_ENV", "ci")
    assert cli.main(["--out", str(tmp_path)]) == 0
    assert (tmp_path / "eval.md").read_text().startswith("## Eval: PASS")
