# sk-ai-evals

sk-ai-evals: generated from the skeletons catalog

Generated from the `ai-evals` template (A5) of the skeletons catalog: evals for the catalog's `ai-rag` service.

> Generated in the catalog's generation pass (2026-11-28) and **not yet verified** by the catalog harness.

## Quick start

```bash
make setup
make eval                 # local/ci: recorded answers (datasets/recorded) + recorded judge verdicts -> reports/eval.md
make eval-live            # stg: a live sample of SAMPLE_SIZE cases against the target, live judge, BUDGET_USD cap
make ci
```

## How it works

| Part | Where | What |
|---|---|---|
| Golden set | `datasets/rag-golden.jsonl` | question, expected facts, expected sources, `answerable: false` for questions the documents cannot answer |
| Code graders | `graders/code.py` | facts present, cites an expected source, declines unanswerable questions, concise: free and exact, on every case |
| Judge | `graders/judge.py` + `prompts/judge.v1.md` | Claude scores 1–5 and checks faithfulness against the cited passages; structured verdict (`messages.parse` into a Pydantic model); stops when the budget is spent |
| Gate | `gate.py` | pass rate, citation rate and judge score against the stage's thresholds; `make eval` exits 1 when it fails |
| Reports | `reports/eval.{json,md}` | the Markdown is ready for a PR comment or a job summary |

| | ci | stg | prod |
|---|---|---|---|
| Answers | recorded | live service, sample of 20 | live service, sample of 5 (monitoring) |
| Judge | recorded | live | live |
| Spend | none | ≤ BUDGET_USD per run | ≤ BUDGET_USD per run |

## The same idea in other tools (`compare/`)

| Tool | Strength | Here |
|---|---|---|
| this harness | your rules, your thresholds, typed and unit-tested, no framework | `make eval` |
| promptfoo | YAML test matrix, many providers, side-by-side prompt comparisons, web viewer | `compare/promptfoo.yaml` (`make compare`) |
| DeepEval | pytest-style tests with ready metrics (faithfulness, answer relevancy) | `compare/deepeval_test.py` |
| Ragas | RAG-specific metrics (faithfulness, context precision/recall) over datasets | `compare/ragas_eval.py` |

Re-record the judge with `JUDGE_MODE=record JUDGE_CASSETTE=judge make eval` (spends tokens), and the answers by
saving real responses of the target under `datasets/recorded/<case id>.json`.
