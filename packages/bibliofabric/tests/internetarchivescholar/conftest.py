"""Shared fixtures and payload loaders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from bibliofabric.internetarchivescholar import InternetArchiveScholarSettings

BASE_URL = "https://scholar.archive.org"
API = "/api/fatcat/v2"
FIXTURES = Path(__file__).parent / "fixtures"

DOI = "10.1371/journal.pone.0000308"
UPPER_DOI = "10.1371/JOURNAL.PONE.0000308"
PMID = "17375194"
PMCID = "PMC1817752"
RELEASE_ID = "b4a24c1e-f109-481a-b2cc-ea3e4c04b6ae"
WORK_ID = "1d098d53-3569-444e-ab73-830938bd1cb1"
WORK_LEGACY_IDENT = "duey2uzvnfce5k3tqmetrpi4we"
CONTAINER_ID = "96cccfeb-fc61-49e2-8a5f-26d332460b8a"
CREATOR_ID = "195c8134-f8f2-42e9-ad12-ee9c75ace7de"
ORCID = "0000-0002-1825-0097"
#: A file of the PLoS ONE release (``release_files.json``).
FILE_ID = "20995619-0374-40fe-8da5-d01b353a2093"
FILE_SHA1 = "e93d035dc12252576b9e23a1e72b5f7cf465a5ed"
#: The DataCite file of ``file.json``.
SAMPLE_FILE_ID = "01a2bf80-de76-7a86-80cf-923e378eb84d"
SAMPLE_FILE_SHA1 = "e534be518caa2bc17cd5d4c068a8600e69f306c5"
ISNI = "1932-6203"

#: A Wayback capture URL as the full-text lookup hands it out (2026-12-29).
WAYBACK = "https://web.archive.org/web/20171112043533/https://core.ac.uk/download/pdf/12211618.pdf"
RAW_WAYBACK = WAYBACK.replace("20171112043533/", "20171112043533id_/")

JSON = {"content-type": "application/json; charset=utf-8"}


def url(path: str, **params: str) -> httpx.URL:
    """The URL of a request as httpx sends it, query included.

    pytest-httpx compares query parameters exactly, so a matcher for a
    lookup or a list route carries every parameter of the request.
    """
    return httpx.URL(f"{BASE_URL}{path}", params=params)


def load_fixture(name: str) -> Any:
    """Load a trimmed live payload (JSON) from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, no environment."""
    return InternetArchiveScholarSettings(
        _env_file=None,
        mailto=None,
        user_agent=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
