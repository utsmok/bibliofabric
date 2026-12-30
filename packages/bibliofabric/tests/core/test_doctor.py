"""Tests for ``python -m bibliofabric.doctor``. No test sends a request to an API."""

from __future__ import annotations

import inspect
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, Self

import httpx
import pytest
from pydantic import model_validator

import bibliofabric
from bibliofabric import ConfigurationError, doctor
from bibliofabric.config import BaseApiSettings
from bibliofabric.core import CoreSettings
from bibliofabric.crossref import CrossrefSettings
from bibliofabric.doctor import (
    PROBES,
    Client,
    build_client,
    classify,
    client_modules,
    credential_values,
    describe,
    main,
    probe_method,
)
from bibliofabric.exceptions import (
    APIError,
    AuthError,
    NetworkError,
    NotFoundError,
    OaiRequestError,
    QuotaExhaustedError,
    RateLimitError,
    ValidationError,
)
from bibliofabric.openalex import OpenAlexClient, OpenAlexSettings
from bibliofabric.ror import RorSettings

SENTINEL = "sk-doctor-sentinel-0123456789"


def test_discovery_matches_the_package() -> None:
    """The clients are the directories with an ``_async/client.py``; each has a probe and a settings prefix."""
    package = Path(bibliofabric.__file__).parent
    on_disk = sorted(
        path.parent.parent.name for path in package.glob("*/_async/client.py")
    )
    assert client_modules() == on_disk
    assert set(PROBES) == set(on_disk)
    assert all(describe(module).prefix for module in on_disk)


@pytest.mark.parametrize("module", client_modules())
def test_probe_binds_on_a_built_client(
    module: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The keyword arguments of each probe fit the method of a client that was built offline."""
    # Wanfang and NASA ADS refuse to build without a key and DSpace without
    # an installation; no request is sent here.
    monkeypatch.setenv("WANFANG_API_KEY", "offline-test-key")
    monkeypatch.setenv("NASADS_API_TOKEN", "offline-test-token")
    monkeypatch.setenv("DSPACE_BASE_URL", "https://dspace.mit.edu")
    client = build_client(describe(module))
    resource, method, kwargs = PROBES[module]
    inspect.signature(probe_method(client, resource, method)).bind(**kwargs)


def test_credential_values() -> None:
    """A credential is a ``SecretStr`` field or a field whose name has a secret hint."""
    openalex = credential_values(OpenAlexSettings(_env_file=None, api_key=None))
    assert list(openalex) == ["OPENALEX_API_KEY"]
    # Crossref types its Plus key as a plain string; the ``token`` hint makes it a credential.
    assert list(credential_values(CrossrefSettings(_env_file=None))) == [
        "CROSSREF_PLUS_TOKEN"
    ]
    assert list(credential_values(CoreSettings(_env_file=None, api_key=None))) == [
        "CORE_API_KEY"
    ]
    assert credential_values(RorSettings(_env_file=None)) == {}


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (ConfigurationError("x"), "not-configured"),
        (AuthError("x"), "auth"),
        (RateLimitError("x"), "rate-limit"),
        (QuotaExhaustedError("x"), "quota"),
        (NetworkError("x"), "network"),
        (TimeoutError("x"), "network"),
        (ValidationError("x", raw={}, error=ValueError("bad")), "changed"),
        (APIError("x", response=httpx.Response(400)), "rejected"),
        (APIError("x", response=httpx.Response(502)), "upstream"),
        (NotFoundError("x", response=httpx.Response(404)), "rejected"),
        (APIError("Expected a JSON array", response=httpx.Response(200)), "changed"),
        (
            OaiRequestError("badArgument", "m", response=httpx.Response(200)),
            "rejected",
        ),
        (RuntimeError("x"), "error"),
    ],
)
def test_classify(error: Exception, expected: str) -> None:
    assert classify(error) == expected


_FIELDS: dict[str, Any] = {
    "auth_scheme": "query",
    "connect_timeout": None,
    "follow_redirects": False,
    "max_requests_per_second": 1_000_000.0,
    "max_concurrency": 5,
    "max_retries": 0,
    "max_retry_wait": 0.05,
    "timeout": 5.0,
    "user_agent": None,
    "mailto": None,
}


def _settings(**fields: Any) -> OpenAlexSettings:
    """Fast settings; ``fields`` are explicit, and a field left out comes from the environment."""
    return OpenAlexSettings(_env_file=None, **(_FIELDS | fields))


def _factory(
    handler: Callable[[httpx.Request], httpx.Response], **fields: Any
) -> Callable[[Client], Any]:
    """Build the OpenAlex client on a mock transport; the tests ask the doctor only for ``openalex``."""

    def build(_client: Client) -> OpenAlexClient:
        http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        return OpenAlexClient(_settings(**fields), http_client=http)

    return build


@pytest.mark.parametrize(
    ("status", "expected"), [(200, "ok"), (500, "upstream"), (401, "auth")]
)
def test_live_status(
    capsys: pytest.CaptureFixture[str], status: int, expected: str
) -> None:
    body = {"meta": {"count": 0}, "results": []} if status == 200 else {"error": "no"}
    code = main(
        ["--live", "--only", "openalex", "--json"],
        factory=_factory(
            lambda _request: httpx.Response(status, json=body), api_key=None
        ),
    )
    (row,) = json.loads(capsys.readouterr().out)
    assert code == (0 if expected == "ok" else 1)
    assert row["client"] == "openalex"
    assert row["prefix"] == "OPENALEX_"
    assert list(row["credentials"]) == ["OPENALEX_API_KEY"]
    assert row["status"] == expected
    assert (row["detail"] == "") is (expected == "ok")


def test_unset_credential(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    """A credential that neither the environment nor ``.env`` provides shows as unset."""
    monkeypatch.chdir(tmp_path)  # no ``.env`` in this directory
    monkeypatch.delenv("OPENALEX_API_KEY", raising=False)
    assert main(["--only", "openalex"]) == 0
    assert "OPENALEX_API_KEY unset" in capsys.readouterr().out
    assert main(["--only", "openalex", "--json"]) == 0
    (row,) = json.loads(capsys.readouterr().out)
    assert row["credentials"] == {"OPENALEX_API_KEY": False}


def test_live_client_that_cannot_be_built(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A ``ConfigurationError`` from the constructor is ``not-configured``."""

    def broken(_client: Client) -> OpenAlexClient:
        raise ConfigurationError("The API needs a key.")

    code = main(["--live", "--only", "openalex", "--json"], factory=broken)
    (row,) = json.loads(capsys.readouterr().out)
    assert code == 1
    assert row["status"] == "not-configured"
    assert row["detail"] == "The API needs a key."


def test_invalid_settings_keep_their_own_row(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A settings value that fails validation shows on its own row and stops nothing."""

    class BrokenSettings(BaseApiSettings):
        @model_validator(mode="after")
        def _refuse(self) -> Self:
            raise ValueError("not a pace")

    broken = Client("openalex", OpenAlexClient, BrokenSettings)
    monkeypatch.setattr(doctor, "describe", lambda _module: broken)
    assert main(["--only", "openalex"]) == 0
    assert "invalid: 1 validation error for BrokenSettings" in capsys.readouterr().out
    assert main(["--only", "openalex", "--live", "--json"]) == 1
    (row,) = json.loads(capsys.readouterr().out)
    assert row["status"] == "not-configured"
    assert row["problem"].startswith("invalid:")


def test_output_never_shows_a_credential(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The table and the JSON name each credential and say whether it is set; the value never appears."""
    monkeypatch.setenv("OPENALEX_API_KEY", SENTINEL)

    def echo(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text=f"bad key {request.url.params['api_key']}")

    runs = [
        ([], 0, "OPENALEX_API_KEY set"),
        (["--json"], 0, '"OPENALEX_API_KEY": true'),
        (["--live"], 1, "OPENALEX_API_KEY set"),
        (["--live", "--json"], 1, '"OPENALEX_API_KEY": true'),
    ]
    for flags, exit_code, shown in runs:
        assert main(["--only", "openalex", *flags], factory=_factory(echo)) == exit_code
        out = capsys.readouterr().out
        assert SENTINEL not in out
        assert shown in out
        if "--live" in flags:
            assert "bad key ***" in out
