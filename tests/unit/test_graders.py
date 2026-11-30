from __future__ import annotations

from pathlib import Path

import pytest

from sk_ai_evals.dataset import Case, load, sample
from sk_ai_evals.graders import code
from sk_ai_evals.target import TargetAnswer

CASE = Case("c", "q?", expected_facts=("30 days",), expected_sources=("policy.md",))
CITED = TargetAnswer("Within 30 days.", [{"title": "policy.md", "cited_text": "..."}])


def test_facts() -> None:
    assert code.facts_present(CASE, CITED).passed
    grade = code.facts_present(CASE, TargetAnswer("soon"))
    assert (grade.passed, grade.score) == (False, 0.0)


def test_citations() -> None:
    assert code.cites_expected_sources(CASE, CITED).passed
    assert not code.cites_expected_sources(CASE, TargetAnswer("x")).passed
    assert not code.cites_expected_sources(CASE, TargetAnswer("x", [{"title": "other.md"}])).passed


def test_unanswerable() -> None:
    unknown = Case("u", "?", answerable=False)
    assert code.handles_unanswerable(
        unknown, TargetAnswer("The documents do not contain that.")
    ).passed
    assert not code.handles_unanswerable(
        unknown, TargetAnswer("It is Jane.", [{"title": "x"}])
    ).passed
    assert not code.handles_unanswerable(CASE, TargetAnswer("", refused=True)).passed


def test_concise() -> None:
    assert code.concise(CASE, CITED).passed
    assert not code.concise(CASE, TargetAnswer("x" * 3000)).passed


def test_dataset_loads_and_samples_stably() -> None:
    cases = load(Path("datasets/rag-golden.jsonl"))
    assert len(cases) == 4
    assert sample(cases, 2) == sample(cases, 2)
    assert sample(cases, 0) == cases


def test_dataset_errors(tmp_path: Path) -> None:
    bad = tmp_path / "bad.jsonl"
    bad.write_text('{"id": "a"}\n')
    with pytest.raises(ValueError, match="missing"):
        load(bad)
    bad.write_text('{"id": "a", "question": "q"}\n{"id": "a", "question": "q"}\n')
    with pytest.raises(ValueError, match="duplicate"):
        load(bad)
