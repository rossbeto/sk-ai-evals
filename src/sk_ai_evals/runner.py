"""Run a dataset against a target: code graders on every case, the judge within the budget."""

from __future__ import annotations

from dataclasses import dataclass, field

import structlog

from sk_ai_evals.dataset import Case
from sk_ai_evals.graders import code
from sk_ai_evals.graders.base import Grade
from sk_ai_evals.graders.judge import Judge
from sk_ai_evals.target import Target


@dataclass(slots=True)
class CaseResult:
    case: Case
    answer_text: str
    grades: list[Grade] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(g.passed for g in self.grades)


@dataclass(slots=True)
class Summary:
    cases: int
    pass_rate: float
    citation_rate: float
    judge_score: float | None
    judged: int
    spent_usd: float


def run(
    cases: list[Case], target: Target, judge: Judge | None, *, budget_usd: float
) -> tuple[list[CaseResult], Summary]:
    log = structlog.get_logger()
    results: list[CaseResult] = []
    for case in cases:
        answer = target.ask(case.id, case.question)
        result = CaseResult(case, answer.text, [grader(case, answer) for grader in code.ALL])
        if judge is not None and judge.spent_usd < budget_usd:
            result.grades.append(judge.grade(case, answer))
        results.append(result)
        log.info("eval.case", case=case.id, passed=result.passed)
    return results, summarise(results, judge.spent_usd if judge else 0.0)


def summarise(results: list[CaseResult], spent: float) -> Summary:
    def rate(name: str) -> float:
        grades = [g for r in results for g in r.grades if g.grader == name]
        return sum(g.passed for g in grades) / len(grades) if grades else 1.0

    judged = [g.score for r in results for g in r.grades if g.grader == "judge"]
    return Summary(
        cases=len(results),
        pass_rate=sum(r.passed for r in results) / len(results) if results else 1.0,
        citation_rate=rate("citations"),
        judge_score=sum(judged) / len(judged) if judged else None,
        judged=len(judged),
        spent_usd=round(spent, 4),
    )
