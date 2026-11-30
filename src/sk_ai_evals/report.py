"""Reports: JSON (machine) and Markdown (PR comment / job summary)."""

from __future__ import annotations

import json
from dataclasses import asdict

from sk_ai_evals.runner import CaseResult, Summary


def to_json(results: list[CaseResult], summary: Summary, failures: list[str]) -> str:
    return json.dumps(
        {
            "summary": asdict(summary),
            "gate": {"passed": not failures, "reasons": failures},
            "cases": [
                {"id": r.case.id, "passed": r.passed, "grades": [asdict(g) for g in r.grades]}
                for r in results
            ],
        },
        indent=2,
    )


def to_markdown(results: list[CaseResult], summary: Summary, failures: list[str]) -> str:
    judge = (
        f"{summary.judge_score:.2f} ({summary.judged} judged)"
        if summary.judge_score is not None
        else "not run"
    )
    lines = [
        f"## Eval: {'PASS' if not failures else 'FAIL'}",
        "",
        "| cases | pass rate | citation rate | judge | spent |",
        "|---|---|---|---|---|",
        f"| {summary.cases} | {summary.pass_rate:.0%} | {summary.citation_rate:.0%} | {judge} | ${summary.spent_usd} |",
        "",
    ]
    lines += [f"- gate: {reason}" for reason in failures]
    failed = [r for r in results if not r.passed]
    if failed:
        lines += ["", "### Failed cases", ""]
        for r in failed:
            why = "; ".join(f"{g.grader}: {g.detail}" for g in r.grades if not g.passed)
            lines.append(f"- `{r.case.id}`: {why}")
    return "\n".join(lines) + "\n"
