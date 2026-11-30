"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path
from typing import Any

import pytest

from bibliofabric.figshare import FigshareSettings

BASE_URL = "https://api.figshare.com/v2/"
FIXTURES = Path(__file__).parent / "fixtures"

ARTICLE_ID = 35160265
COLLECTION_ID = 8875204
PROJECT_ID = 284749
FILE_ID = 72056014


def load_fixture(name: str) -> Any:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    if not name.endswith(".json"):
        name = f"{name}.json"
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, no credentials."""
    return FigshareSettings(
        _env_file=None,
        api_token=None,
        mailto=None,
        user_agent=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )


def article(article_id: int = ARTICLE_ID, **fields) -> dict[str, Any]:
    """A full article payload that validates against the model."""
    payload: dict[str, Any] = load_fixture("article")
    payload.update(fields)
    payload["id"] = article_id
    return payload


def slim_article(article_id: int = ARTICLE_ID, **fields) -> dict[str, Any]:
    """A slim list-entry payload that validates against the model."""
    payload: dict[str, Any] = load_fixture("articles_page")[0]
    payload.update(fields)
    payload["id"] = article_id
    return payload


def collection(collection_id: int = COLLECTION_ID, **fields) -> dict[str, Any]:
    """A full collection payload that validates against the model."""
    payload: dict[str, Any] = load_fixture("collection")
    payload.update(fields)
    payload["id"] = collection_id
    return payload


def project(project_id: int = PROJECT_ID, **fields) -> dict[str, Any]:
    """A full project payload that validates against the model."""
    payload: dict[str, Any] = load_fixture("project")
    payload.update(fields)
    payload["id"] = project_id
    return payload
