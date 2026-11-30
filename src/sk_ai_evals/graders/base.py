"""What every grader returns."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class Grade:
    grader: str
    passed: bool
    score: float  # 0..1 for code graders, 1..5 for the judge
    detail: str = ""


@dataclass(frozen=True, slots=True)
class TargetAnswer:
    """What the system under test answered."""

    text: str
    citations: list[dict[str, Any]] = field(default_factory=list)
    refused: bool = False
    status: int = 200
