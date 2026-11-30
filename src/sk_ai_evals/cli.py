"""``python -m sk_ai_evals.cli`` (or ``make eval``): run the stage's eval and apply its gate."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sk_ai_evals import dataset, gate, report, runner
from sk_ai_evals.config.logging import configure_logging
from sk_ai_evals.config.settings import get_settings
from sk_ai_evals.graders.judge import Judge
from sk_ai_evals.llm.client import make_client
from sk_ai_evals.target import HttpTarget, RecordedTarget, Target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the eval for APP_ENV and apply the gate.")
    parser.add_argument("--out", type=Path, default=Path("reports"))
    parser.add_argument("--no-judge", action="store_true")
    args = parser.parse_args(argv)

    settings = get_settings()
    settings.require_secrets()
    configure_logging(
        level=settings.log_level,
        fmt=settings.log_format,
        env=settings.app_env,
        service=settings.service_name,
        version=settings.version,
    )
    cases = dataset.sample(dataset.load(settings.dataset), settings.sample_size)
    target: Target = (
        HttpTarget(settings.target_url)
        if settings.eval_mode == "live"
        else RecordedTarget(settings.recorded_dir)
    )
    judge = (
        None
        if args.no_judge
        else Judge(make_client(settings.judge), settings.judge, min_score=settings.min_judge_score)
    )
    results, summary = runner.run(cases, target, judge, budget_usd=settings.budget_usd)
    thresholds = gate.Thresholds(
        settings.min_pass_rate, settings.min_citation_rate, settings.min_judge_score
    )
    failures = gate.check(summary.pass_rate, summary.citation_rate, summary.judge_score, thresholds)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "eval.json").write_text(
        report.to_json(results, summary, failures), encoding="utf-8"
    )
    markdown = report.to_markdown(results, summary, failures)
    (args.out / "eval.md").write_text(markdown, encoding="utf-8")
    print(markdown)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
