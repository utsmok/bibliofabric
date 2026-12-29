"""Shared fixtures and payload loaders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path
from typing import Any

import pytest

from bibliofabric.mendeleydata import MendeleyDataSettings

BASE_URL = "https://data.mendeley.com/public-api"
OAI_URL = "https://data.mendeley.com/oai"
FIXTURES = Path(__file__).parent / "fixtures"

DATASET_ID = "2ysyhzww6t"
FILE_ID = "8949aca8-de4d-4831-9155-83b8d926fc88"
CUSTOMER_ID = "7377952c-6404-4428-bbfc-77242cfc301e"
FILE_BUCKET_URL = (
    "https://prod-dcd-datasets-public-files-eu-west-1.s3.eu-west-1.amazonaws.com/"
    "9dc70ca4-9700-40a1-b527-68257f739a00"
)


def load_fixture(name: str) -> Any:
    """Load a trimmed live payload (JSON) or document (XML) from ``tests/fixtures``."""
    path = FIXTURES / name
    if path.suffix == ".xml":
        return path.read_text(encoding="utf-8")
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, no environment."""
    return MendeleyDataSettings(
        _env_file=None,
        mailto=None,
        user_agent=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
