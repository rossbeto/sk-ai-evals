"""Code graders: deterministic, free, run on every case."""

from __future__ import annotations

from sk_ai_evals.dataset import Case
from sk_ai_evals.graders.base import Grade, TargetAnswer

MAX_CHARS = 2500


def facts_present(case: Case, answer: TargetAnswer) -> Grade:
    if not case.expected_facts:
        return Grade("facts", True, 1.0, "no expected facts")
    text = answer.text.lower()
    found = [fact for fact in case.expected_facts if fact.lower() in text]
    score = len(found) / len(case.expected_facts)
    missing = [f for f in case.expected_facts if f not in found]
    return Grade(
        "facts", score == 1.0, score, f"missing: {missing}" if missing else "all facts present"
    )


def cites_expected_sources(case: Case, answer: TargetAnswer) -> Grade:
    if not case.answerable:
        return Grade("citations", True, 1.0, "unanswerable case")
    titles = {str(c.get("title", "")) for c in answer.citations}
    if not titles:
        return Grade("citations", False, 0.0, "no citations")
    expected = set(case.expected_sources)
    hit = expected & titles if expected else titles
    return Grade("citations", bool(hit), 1.0 if hit else 0.0, f"cited {sorted(titles)}")


def handles_unanswerable(case: Case, answer: TargetAnswer) -> Grade:
    """An unanswerable question must be declined politely, not answered from memory."""
    if case.answerable:
        return Grade("unanswerable", not answer.refused, 1.0 if not answer.refused else 0.0, "")
    says_unknown = any(
        p in answer.text.lower()
        for p in ("do not contain", "don't contain", "not in the documents", "no information")
    )
    ok = says_unknown and not answer.citations
    return Grade("unanswerable", ok, 1.0 if ok else 0.0, "declined" if ok else "answered anyway")


def concise(case: Case, answer: TargetAnswer) -> Grade:
    ok = 0 < len(answer.text) <= MAX_CHARS or (
        not case.answerable and len(answer.text) <= MAX_CHARS
    )
    return Grade("concise", ok, 1.0 if ok else 0.0, f"{len(answer.text)} characters")


ALL = (facts_present, cites_expected_sources, handles_unanswerable, concise)
