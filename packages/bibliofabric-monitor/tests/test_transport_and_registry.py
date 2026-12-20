"""Unit tests for transport helpers and spec discovery; no network access."""

import email.utils
import time
from pathlib import Path

import httpx

from bibliofabric.semanticscholar.config import SemanticScholarSettings
from bibliofabric_monitor.registry import discover, excluded_apis
from bibliofabric_monitor.runner import Runner
from bibliofabric_monitor.spec import ApiBattery, ErrorConvention, Req
from bibliofabric_monitor.specs.semanticscholar import _auth, _client
from bibliofabric_monitor.transport import RecordingClient, _retry_after_seconds


def test_retry_after_seconds_parses_delay_seconds() -> None:
    assert _retry_after_seconds({"retry-after": "5"}) == 5.0


def test_retry_after_seconds_parses_http_date() -> None:
    future = email.utils.formatdate(time.time() + 120, usegmt=True)
    value = _retry_after_seconds({"retry-after": future})
    assert value is not None
    assert value >= 100  # the raw date; transport.send applies the cap


def test_retry_after_seconds_rejects_garbage() -> None:
    assert _retry_after_seconds({"retry-after": "soon"}) is None


def test_retry_after_seconds_missing_header() -> None:
    assert _retry_after_seconds({}) is None


def test_registry_includes_the_reference_specs() -> None:
    specs = discover()
    assert {"openalex", "crossref"} <= set(specs)
    assert not set(specs) & set(excluded_apis())
    for name, spec in specs.items():
        assert spec.battery.api == name
        assert len(spec.battery.cases) == 6
        assert {case.probe.value for case in spec.battery.cases} == {
            "P1",
            "P2",
            "P3",
            "P4",
            "P5",
            "P6",
        }


def test_registry_excludes_the_uncredentialed_apis() -> None:
    excluded = excluded_apis()
    assert set(excluded) == {"base", "core", "nasads", "openpolicyfinder"}
    assert all("credential" in reason for reason in excluded.values())


def test_discover_includes_credentialed_api_when_credential_present() -> None:
    assert "dblp" in discover(only=["dblp"], credentials={})
    assert "core" not in discover(only=["core"], credentials={})
    core_specs = discover(only=["core"], credentials={"CORE_API_KEY": "test-key"})
    assert "core" in core_specs
    assert "nasads" in discover(
        only=["nasads"], credentials={"NASADS_API_TOKEN": "test-token"}
    )
    assert "openpolicyfinder" in discover(
        only=["openpolicyfinder"],
        credentials={"OPENPOLICYFINDER_API_KEY": "test-key"},
    )


async def test_recording_client_enforces_max_requests_per_api(tmp_path: Path) -> None:
    sent = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal sent
        sent += 1
        return httpx.Response(200, json={"ok": True})

    rows: list[dict[str, object]] = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = RecordingClient(
            api="test",
            min_interval=0.0,
            raw_dir=tmp_path,
            sink=rows.append,
            user_agent="test",
            max_requests_per_api=2,
            http_client=http_client,
        )
        first = await client.send("r1", Req(url="https://example.org/1"))
        second = await client.send("r2", Req(url="https://example.org/2"))
        third = await client.send("r3", Req(url="https://example.org/3"))
    assert first.problem is None
    assert second.problem is None
    assert third.response is None
    assert third.problem == "request_budget_exceeded_2_of_2"
    assert sent == 2
    assert rows[-1]["problem"] == "request_budget_exceeded_2_of_2"


async def test_runner_caches_failed_baseline_per_run(tmp_path: Path) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(404, json={"error": "not found"})

    battery = ApiBattery(
        api="stub",
        error_convention=ErrorConvention.HTTP_STATUS,
        count=lambda r: None,
        ids=lambda r: [],
        native_error=lambda r: None,
        echoed_page_size=lambda r: None,
        has_next_link=lambda r: False,
        cases=[],
    )
    runner = Runner(
        run_id="t",
        suite="battery",
        out_dir=tmp_path,
        env_path=tmp_path / "absent.env",
        api_names=["openalex"],
    )
    shared = Req(url="https://example.org/shared")
    cache: dict = {}
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = RecordingClient(
            api="stub",
            min_interval=0.0,
            raw_dir=tmp_path,
            sink=lambda row: None,
            user_agent="test",
            http_client=http_client,
        )
        first = await runner._send_baseline(battery, "r1", shared, client, cache)
        second = await runner._send_baseline(battery, "r2", shared, client, cache)
    assert calls == 1
    assert first == second


def test_semanticscholar_auth_and_client_use_api_key_when_configured() -> None:
    assert _auth({}) is None
    keyed = _auth({"SEMANTICSCHOLAR_API_KEY": "s2-test-key"})
    assert keyed is not None
    assert keyed.headers == {"x-api-key": "s2-test-key"}

    keyless_client = _client({})
    assert isinstance(keyless_client.settings, SemanticScholarSettings)
    assert keyless_client.settings.api_key is None
    keyed_client = _client({"SEMANTICSCHOLAR_API_KEY": "s2-test-key"})
    assert isinstance(keyed_client.settings, SemanticScholarSettings)
    assert keyed_client.settings.api_key is not None
    assert keyed_client.settings.api_key.get_secret_value() == "s2-test-key"


async def test_recording_client_skips_raw_body_unless_license_allows(
    tmp_path: Path,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"ok": True})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        restricted_dir = tmp_path / "restricted"
        client_no = RecordingClient(
            api="test",
            min_interval=0.0,
            raw_dir=restricted_dir,
            sink=lambda row: None,
            user_agent="test",
            license_allows_excerpt=False,
            http_client=http_client,
        )
        out_no = await client_no.send("ref1", Req(url="https://example.org/a"))
        assert out_no.response is not None and len(out_no.response.sha256) == 64
        assert out_no.response.excerpt is None
        assert not restricted_dir.exists()

        cc0_dir = tmp_path / "cc0"
        client_yes = RecordingClient(
            api="test",
            min_interval=0.0,
            raw_dir=cc0_dir,
            sink=lambda row: None,
            user_agent="test",
            license_allows_excerpt=True,
            http_client=http_client,
        )
        out_yes = await client_yes.send("ref2", Req(url="https://example.org/b"))
        assert out_yes.response is not None
        assert (cc0_dir / f"{out_yes.response.sha256}.gz").is_file()
