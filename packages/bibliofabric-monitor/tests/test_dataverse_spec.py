"""Unit and secret-guard tests for the Dataverse monitor spec."""

import importlib
import json
from pathlib import Path

import httpx
import pytest

from bibliofabric.dataverse import DATAVERSE_KEY_HEADER
from bibliofabric_monitor.guard import scan_directory
from bibliofabric_monitor.runner import _run_targeted, _with_auth
from bibliofabric_monitor.spec import AuthResult, ProbeContext
from bibliofabric_monitor.specs import dataverse as dataverse_spec
from bibliofabric_monitor.storage import RunStore
from bibliofabric_monitor.transport import RecordingClient, load_credentials


def test_dataverse_auth_returns_header_when_key_present() -> None:
    result = dataverse_spec._auth({"DATAVERSE_API_KEY": "test-key"})
    assert result == AuthResult(headers={DATAVERSE_KEY_HEADER: "test-key"})
    assert dataverse_spec.BATTERY.auth is dataverse_spec._auth


@pytest.mark.parametrize(
    "credentials",
    [
        {},
        {"DATAVERSE_API_KEY": ""},
        {"DATAVERSE_API_KEY": "   "},
    ],
)
def test_dataverse_auth_returns_none_when_key_absent(
    credentials: dict[str, str],
) -> None:
    assert dataverse_spec._auth(credentials) is None


async def test_file_id_nesting_raw_attaches_auth_header_to_both_requests(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("DATAVERSE_BASE_URL", raising=False)
    seen_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_requests.append(request)
        if request.url.path.endswith("/search"):
            return httpx.Response(
                200,
                json={
                    "status": "OK",
                    "data": {
                        "total_count": 1,
                        "items": [
                            {
                                "name": "public.csv",
                                "type": "file",
                                "file_id": 12345,
                                "restricted": False,
                            }
                        ],
                    },
                },
            )
        if request.url.path.endswith("/files/12345"):
            return httpx.Response(
                200,
                json={
                    "status": "OK",
                    "data": {"dataFile": {"id": 12345, "filename": "public.csv"}},
                },
            )
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as raw_http:
        recording = RecordingClient(
            api="dataverse",
            min_interval=0.0,
            raw_dir=tmp_path / "raw",
            sink=lambda _row: None,
            user_agent="test",
            http_client=raw_http,
        )
        ctx = ProbeContext(
            client=recording,
            credentials={"DATAVERSE_API_KEY": "test-dataverse-key-12345"},
            api="dataverse",
        )
        obs = await dataverse_spec._file_id_nesting_raw(ctx)

    assert obs.reproduced is True
    assert len(seen_requests) == 2
    assert seen_requests[0].url.path.endswith("/search")
    assert seen_requests[1].url.path.endswith("/files/12345")
    for req in seen_requests:
        assert req.headers.get(DATAVERSE_KEY_HEADER) == "test-dataverse-key-12345"


async def test_file_id_nesting_raw_omits_auth_header_when_key_unset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("DATAVERSE_BASE_URL", raising=False)
    seen_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_requests.append(request)
        if request.url.path.endswith("/search"):
            return httpx.Response(
                200,
                json={
                    "status": "OK",
                    "data": {
                        "total_count": 1,
                        "items": [{"file_id": 54321, "restricted": False}],
                    },
                },
            )
        return httpx.Response(
            200,
            json={"status": "OK", "data": {"dataFile": {"id": 54321}}},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as raw_http:
        recording = RecordingClient(
            api="dataverse",
            min_interval=0.0,
            raw_dir=tmp_path / "raw",
            sink=lambda _row: None,
            user_agent="test",
            http_client=raw_http,
        )
        ctx = ProbeContext(client=recording, credentials={}, api="dataverse")
        obs = await dataverse_spec._file_id_nesting_raw(ctx)

    assert obs.reproduced is True
    assert len(seen_requests) == 2
    for req in seen_requests:
        assert DATAVERSE_KEY_HEADER not in req.headers


@pytest.mark.parametrize(
    ("env_value", "expected_base"),
    [
        (None, "https://dataverse.harvard.edu/api/v1"),
        ("", "https://dataverse.harvard.edu/api/v1"),
        ("https://dataverse.nl/api/v1", "https://dataverse.nl/api/v1"),
        ("https://dataverse.nl/api/v1/", "https://dataverse.nl/api/v1"),
    ],
)
async def test_dataverse_base_url_override_for_battery_targeted_and_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    env_value: str | None,
    expected_base: str,
) -> None:
    if env_value is None:
        monkeypatch.delenv("DATAVERSE_BASE_URL", raising=False)
    else:
        monkeypatch.setenv("DATAVERSE_BASE_URL", env_value)

    try:
        reloaded = importlib.reload(dataverse_spec)
        actual_base = reloaded.BASE_URL
        actual_search = reloaded.SEARCH
        assert actual_base == expected_base
        assert actual_search == f"{expected_base}/search"

        for case in reloaded.BATTERY.cases:
            assert case.request.url.startswith(f"{expected_base}/")
            for baseline in case.baselines.values():
                assert baseline.url.startswith(f"{expected_base}/")

        client = reloaded._client({})
        try:
            assert str(client._settings.base_url) == f"{expected_base}/"
        finally:
            await client.aclose()

        seen_urls: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen_urls.append(str(request.url))
            if request.url.path.endswith("/search"):
                return httpx.Response(
                    200,
                    json={
                        "status": "OK",
                        "data": {
                            "total_count": 1,
                            "items": [{"file_id": 777, "restricted": False}],
                        },
                    },
                )
            return httpx.Response(
                200,
                json={"status": "OK", "data": {"dataFile": {"id": 777}}},
            )

        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as raw_http:
            recording = RecordingClient(
                api="dataverse",
                min_interval=0.0,
                raw_dir=tmp_path / "raw",
                sink=lambda _row: None,
                user_agent="test",
                http_client=raw_http,
            )
            ctx = ProbeContext(client=recording, credentials={}, api="dataverse")
            obs = await reloaded._file_id_nesting_raw(ctx)

        assert obs.reproduced is True
        assert seen_urls[0].startswith(f"{expected_base}/search?")
        assert seen_urls[1] == f"{expected_base}/files/777"
    finally:
        monkeypatch.delenv("DATAVERSE_BASE_URL", raising=False)
        importlib.reload(dataverse_spec)


async def test_dataverse_key_redacted_and_base_url_not_flagged_by_secret_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    secret_key = "dv-super-secret-api-key-987654"
    public_host = "https://dataverse.nl/api/v1"
    monkeypatch.setenv("DATAVERSE_API_KEY", secret_key)
    monkeypatch.setenv("DATAVERSE_BASE_URL", public_host)

    # load_credentials must pick up DATAVERSE_API_KEY and ignore DATAVERSE_BASE_URL.
    credentials = load_credentials(tmp_path / "absent.env")
    assert credentials.get("DATAVERSE_API_KEY") == secret_key
    assert "DATAVERSE_BASE_URL" not in credentials

    run_dir = tmp_path / "run"
    store = RunStore(run_dir)
    seen_headers: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_headers.append(request.headers.get(DATAVERSE_KEY_HEADER))
        if request.url.path.endswith("/search"):
            return httpx.Response(
                200,
                json={
                    "status": "OK",
                    "data": {
                        "total_count": 1,
                        "items": [{"file_id": 4242, "restricted": False}],
                    },
                },
            )
        return httpx.Response(
            200,
            json={"status": "OK", "data": {"dataFile": {"id": 4242}}},
        )

    battery = dataverse_spec._build_battery(public_host)
    auth = dataverse_spec._auth(credentials)
    p6_case = next(c for c in battery.cases if c.probe.value == "P6")
    probe = next(
        p for p in dataverse_spec.TARGETED if p.probe_id == "dataverse.file-id-nesting"
    )
    monkeypatch.setattr(probe, "client", None)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as raw_http:
        recording = RecordingClient(
            api="dataverse",
            min_interval=0.0,
            raw_dir=store.raw_dir,
            sink=store.append_request,
            user_agent="test",
            http_client=raw_http,
        )
        await recording.send("dataverse.battery.P6", _with_auth(auth, p6_case.request))
        ctx = ProbeContext(client=recording, credentials=credentials, api="dataverse")
        row = await _run_targeted(probe, ctx)
        store.append_result(row)

    # All 3 raw requests (P6 + 2 targeted requests) carried the key on the wire.
    assert seen_headers == [secret_key, secret_key, secret_key]

    requests_text = (run_dir / "requests.jsonl").read_text(encoding="utf-8")
    results_text = (run_dir / "results.jsonl").read_text(encoding="utf-8")
    assert secret_key not in requests_text
    assert secret_key not in results_text
    assert public_host in requests_text

    # Every recorded request redacted X-Dataverse-key.
    for line in requests_text.splitlines():
        parsed = json.loads(line)
        assert parsed["request_headers"][DATAVERSE_KEY_HEADER] == "[REDACTED]"

    # Fail-closed guard passes with zero leaks and no false positives on public_host.
    assert scan_directory(run_dir, credentials) == []
