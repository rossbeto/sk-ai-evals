"""Golden datasets: one JSON object per line (question, expected facts, expected sources, tags)."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Case:
    id: str
    question: str
    expected_facts: tuple[str, ...] = ()
    expected_sources: tuple[str, ...] = ()
    answerable: bool = True
    tags: tuple[str, ...] = field(default_factory=tuple)


def load(path: Path) -> list[Case]:
    cases: list[Case] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        raw = json.loads(line)
        try:
            cases.append(
                Case(
                    id=str(raw["id"]),
                    question=str(raw["question"]),
                    expected_facts=tuple(raw.get("expected_facts", [])),
                    expected_sources=tuple(raw.get("expected_sources", [])),
                    answerable=bool(raw.get("answerable", True)),
                    tags=tuple(raw.get("tags", [])),
                )
            )
        except KeyError as exc:
            raise ValueError(f"{path}:{number}: missing {exc}") from exc
    if len({c.id for c in cases}) != len(cases):
        raise ValueError(f"{path}: duplicate case ids")
    return cases


def sample(cases: list[Case], size: int, *, seed: int = 7) -> list[Case]:
    """A stable sample (same seed, same cases) for live runs on a budget; 0 = every case."""
    if size <= 0 or size >= len(cases):
        return list(cases)
    return sorted(random.Random(seed).sample(cases, size), key=lambda c: c.id)  # noqa: S311 - sampling, not security
