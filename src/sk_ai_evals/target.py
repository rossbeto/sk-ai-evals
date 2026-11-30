"""The system under test: the ai-rag API over HTTP, or its recorded answers (ci)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol

import httpx

from .graders.base import TargetAnswer

__all__ = ["HttpTarget", "RecordedTarget", "Target", "TargetAnswer"]


class Target(Protocol):
    def ask(self, case_id: str, question: str) -> TargetAnswer: ...


class HttpTarget:
    def __init__(
        self, base_url: str, *, timeout: float = 120.0, transport: httpx.BaseTransport | None = None
    ) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout, transport=transport)

    def ask(self, case_id: str, question: str) -> TargetAnswer:  # noqa: ARG002 - the id is for recorded targets
        response = self._http.post("/api/v1/ask", json={"question": question})
        if response.status_code == 422 and "declined" in response.text:
            return TargetAnswer("", refused=True, status=422)
        response.raise_for_status()
        body = response.json()
        return TargetAnswer(
            str(body.get("answer", "")),
            list(body.get("citations", [])),
            status=response.status_code,
        )


class RecordedTarget:
    """Answers recorded from a real run (``datasets/recorded/<case id>.json``): ci grades without a target."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def ask(self, case_id: str, question: str) -> TargetAnswer:  # noqa: ARG002 - recorded by id
        raw = json.loads((self.folder / f"{case_id}.json").read_text(encoding="utf-8"))
        return TargetAnswer(
            str(raw.get("answer", "")),
            list(raw.get("citations", [])),
            bool(raw.get("refused", False)),
        )
