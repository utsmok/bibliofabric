"""Shared fixtures and payload builders used by both test variants.

Settings are built with every field explicit (and ``_env_file=None``) so the
suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import httpx
import pytest

from bibliofabric.sciencedatabank import ScienceDataBankSettings

BASE_URL = "https://www.scidb.cn"
LISTING_URL = f"{BASE_URL}/api/gin-sdb-filetree/public/file/childrenFileListByPath"
DATACITE_URL = "https://api.datacite.org/dois"
DOWNLOAD_URL = "https://download.scidb.cn/download"
DATASET = "eb551586f6154b4f9968eb4a6ad97dac"
SMALL_DATASET = "64ae815af04a4ca5b0ae3cfd77dd7422"
FOLDER_DATASET = "98801e186aef47e79f7b7c8b6ad75804"
SUBDIR = "/V1/07_公开数据仓库"
FIXTURES = Path(__file__).parent / "fixtures"
SUCCESS = {"code": 20000, "message": "成功", "messageEn": "Success"}


def load_fixture(name: str) -> dict:
    """Load a trimmed live payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def envelope(entries: list[dict]) -> dict:
    """Build a successful listing envelope around ``entries``."""
    return {**SUCCESS, "data": entries}


def listing(pages: dict[str, list[dict]], httpx_mock) -> list[httpx.Request]:
    """Answer every listing POST with the page ``pages`` holds for its path.

    An unknown path answers an empty page, as the live route does for a
    missing dataset or a wrong version. Returns the list of requests seen,
    which grows as the client walks.
    """
    seen: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        body = json.loads(request.read())
        entries = pages.get(body["path"], [])
        start = body["lastIndex"]
        return httpx.Response(
            200, json=envelope(entries[start : start + body["pageSize"]])
        )

    httpx_mock.add_callback(respond, url=LISTING_URL, method="POST", is_reusable=True)
    return seen


def bodies(requests: list[httpx.Request]) -> list[dict]:
    """Return the JSON bodies of the listing ``requests``."""
    return [json.loads(request.read()) for request in requests]


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries."""
    return ScienceDataBankSettings(
        _env_file=None,
        base_url=BASE_URL,
        download_base_url=DOWNLOAD_URL,
        mailto=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=4,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
