"""Shared payload builders and fixture bodies used by both test variants."""

import json
import os
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def _isolate_stavrophora_env(monkeypatch, request):
    """Keep shell-exported ``STAVROPHORA_*`` variables out of offline tests.

    Exported variables break settings construction outright (pydantic-settings
    parses ``STAVROPHORA_RATE_LIMITS`` eagerly) and would override the explicit
    values every test passes. Live tests keep the environment: they are the
    only place that may read it.
    """
    if "live_api" in request.keywords:
        return
    for name in list(os.environ):
        if name.startswith("STAVROPHORA_"):
            monkeypatch.delenv(name, raising=False)


def fixture(name: str) -> dict:
    """Load a trimmed real response body from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


def works_envelope(items: list[dict], **message: object) -> dict:
    """Build a minimal Crossref list envelope around the given items."""
    message.setdefault("total-results", len(items))
    return {
        "status": "ok",
        "message-type": "work-list",
        "message": {"items": items, **message},
    }


def work(doi: str) -> dict:
    """Minimal work record that parses into ``Work``."""
    return {"DOI": doi, "title": [f"Work {doi}"], "type": "journal-article"}
