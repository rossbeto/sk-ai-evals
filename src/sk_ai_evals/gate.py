"""The eval gate: does a run meet the stage's thresholds? (Pure; the CLI turns it into an exit code.)"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Thresholds:
    min_pass_rate: float
    min_citation_rate: float
    min_judge_score: float


def check(
    pass_rate: float, citation_rate: float, judge_score: float | None, t: Thresholds
) -> list[str]:
    """Reasons the gate fails; empty when it passes. No judge score (budget or recorded run) is not a failure."""
    reasons = []
    if pass_rate < t.min_pass_rate:
        reasons.append(f"pass rate {pass_rate:.0%} < {t.min_pass_rate:.0%}")
    if citation_rate < t.min_citation_rate:
        reasons.append(f"citation rate {citation_rate:.0%} < {t.min_citation_rate:.0%}")
    if judge_score is not None and judge_score < t.min_judge_score:
        reasons.append(f"judge score {judge_score:.2f} < {t.min_judge_score:.2f}")
    return reasons
