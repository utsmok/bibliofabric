"""Unit tests for transport helpers and spec discovery; no network access."""

import email.utils
import time
from pathlib import Path

import httpx
import pytest

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.hkdir.filters import DbhFilter
from bibliofabric.semanticscholar.config import SemanticScholarSettings
from bibliofabric_monitor.classify import (
    Classification,
    ClientOutcome,
    RawOutcome,
    RawRecord,
)
from bibliofabric_monitor.registry import discover, excluded_apis
from bibliofabric_monitor.runner import Runner, _observe_client
from bibliofabric_monitor.spec import (
    ApiBattery,
    ErrorConvention,
    Probe,
    ProbeContext,
    Req,
)
from bibliofabric_monitor.specs import (
    hkdir as hkdir_spec,
    icite as icite_spec,
    nihreporter as nihreporter_spec,
    ols as ols_spec,
    pubtator as pubtator_spec,
)
from bibliofabric_monitor.specs.semanticscholar import _auth, _client
from bibliofabric_monitor.transport import (
    RecordedResponse,
    RecordingClient,
    _retry_after_seconds,
)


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
    assert set(excluded) == {
        "base",
        "core",
        "nasads",
        "openpolicyfinder",
        "wanfang",
    }
    assert excluded["base"] == "the BASE_API_KEY secret is not set"
    assert excluded["core"] == "the CORE_API_KEY secret is not set"
    assert excluded["wanfang"] == "the WANFANG_API_KEY secret is not set"


def test_discover_includes_credentialed_api_when_credential_present() -> None:
    assert "dblp" in discover(only=["dblp"], credentials={})
    assert "base" not in discover(only=["base"], credentials={})
    assert "core" not in discover(only=["core"], credentials={})
    assert "wanfang" not in discover(only=["wanfang"], credentials={})
    assert "base" in discover(
        only=["base"], credentials={"BASE_API_KEY": "test-base-key"}
    )
    core_specs = discover(only=["core"], credentials={"CORE_API_KEY": "test-key"})
    assert "core" in core_specs
    assert "nasads" in discover(
        only=["nasads"], credentials={"NASADS_API_TOKEN": "test-token"}
    )
    assert "openpolicyfinder" in discover(
        only=["openpolicyfinder"],
        credentials={"OPENPOLICYFINDER_API_KEY": "test-key"},
    )
    assert "wanfang" in discover(
        only=["wanfang"], credentials={"WANFANG_API_KEY": "test-wanfang-key"}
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


def test_registry_discovers_all_65_specs_including_six_production_sources() -> None:
    all_credentials = {
        "BASE_API_KEY": "test-base",
        "CORE_API_KEY": "test-core",
        "NASADS_API_TOKEN": "test-nasads",
        "OPENPOLICYFINDER_API_KEY": "test-opf",
        "WANFANG_API_KEY": "test-wanfang",
    }
    specs = discover(credentials=all_credentials)
    assert len(specs) == 65
    new_sources = {"dspace", "icite", "jct", "ols", "openapc", "pubtator"}
    assert new_sources <= set(specs)
    expected_probes = {probe.value for probe in Probe}
    for name in new_sources:
        spec = specs[name]
        assert spec.battery.api == name
        assert len(spec.battery.cases) == 6
        assert {case.probe.value for case in spec.battery.cases} == expected_probes
        assert len(spec.targeted) >= 1
        for targeted in spec.targeted:
            assert targeted.api == name
            assert targeted.probe_id.startswith(f"{name}.")


def test_every_bibliofabric_client_has_a_monitor_spec() -> None:
    """CI coverage guard: every client defining _async/client.py has a monitor spec."""
    repo_root = Path(__file__).resolve().parents[3]
    clients_root = repo_root / "packages" / "bibliofabric" / "src" / "bibliofabric"
    internal_packages = {"_async", "_sync", "export", "references"}
    client_names = sorted(
        entry.name
        for entry in clients_root.iterdir()
        if entry.is_dir()
        and entry.name not in internal_packages
        and (entry / "_async" / "client.py").is_file()
    )
    assert client_names, f"No client packages found under {clients_root}"

    all_credentials = {
        "BASE_API_KEY": "test-base",
        "CORE_API_KEY": "test-core",
        "NASADS_API_TOKEN": "test-nasads",
        "OPENPOLICYFINDER_API_KEY": "test-opf",
        "WANFANG_API_KEY": "test-wanfang",
    }
    specs = discover(credentials=all_credentials)
    missing = sorted(set(client_names) - set(specs))
    assert missing == [], (
        f"Clients missing monitor specs under bibliofabric_monitor.specs: {missing}"
    )
    expected_probes = {probe.value for probe in Probe}
    for name in client_names:
        spec = specs[name]
        assert spec.battery.api == name
        assert len(spec.battery.cases) == 6
        assert {case.probe.value for case in spec.battery.cases} == expected_probes


def test_hkdir_clause_matches_dbh_filter_json_shape() -> None:
    expected = DbhFilter(
        variabel=hkdir_spec.JOURNAL_VARIABLE,
        filter="item",
        values=[hkdir_spec.EXAMPLE_JOURNAL_ID],
    ).model_dump(mode="json")
    actual = hkdir_spec._clause(
        hkdir_spec.JOURNAL_VARIABLE, "item", [hkdir_spec.EXAMPLE_JOURNAL_ID]
    )
    assert actual == expected
    assert "selection" in actual

    p2_case = next(c for c in hkdir_spec.BATTERY.cases if c.probe is Probe.P2)
    assert isinstance(p2_case.request.json, dict)
    p2_filter = p2_case.request.json["filter"][0]
    assert "variabl" in p2_filter
    assert "variabel" not in p2_filter
    assert "selection" in p2_filter
    assert "exclude" in p2_filter["selection"]

    p6_case = next(c for c in hkdir_spec.BATTERY.cases if c.probe is Probe.P6)
    assert isinstance(p6_case.request.json, dict)
    assert p6_case.request.json["filter"] == [expected]


def test_hkdir_count_returns_zero_on_empty_204_response() -> None:
    response = RecordedResponse(
        status_code=204,
        headers={},
        body=b"",
        elapsed_ms=5,
        sha256="0" * 64,
        method="POST",
        url=hkdir_spec.QUERY_URL,
        excerpt=None,
    )
    assert hkdir_spec._count(response) == 0
    assert hkdir_spec._ids(response) == []


async def test_nihreporter_p4_client_guards_locally_without_network(
    tmp_path: Path,
) -> None:
    p4_case = next(c for c in nihreporter_spec.BATTERY.cases if c.probe is Probe.P4)
    assert p4_case.client_call is not None
    assert p4_case.expected_client_outcome is ClientOutcome.CLIENT_GUARDED

    async with httpx.AsyncClient() as http_client:
        client = RecordingClient(
            api="nihreporter",
            min_interval=0.0,
            raw_dir=tmp_path,
            sink=lambda row: None,
            user_agent="test",
            http_client=http_client,
        )
        ctx = ProbeContext(client=client, credentials={}, api="nihreporter")
        with pytest.raises(ConfigurationError):
            await p4_case.client_call(ctx)
        outcome, _, details = await _observe_client(
            p4_case.client_call,
            ctx,
            RawRecord(probe=Probe.P4, error_convention=ErrorConvention.HTTP_STATUS),
            Classification(RawOutcome.CONFORMANT_STATUS),
        )
    assert outcome is ClientOutcome.CLIENT_GUARDED
    assert details is not None and details["exception"] == "ConfigurationError"


async def test_new_spec_local_guards_raise_configuration_error(tmp_path: Path) -> None:
    async with httpx.AsyncClient() as http_client:
        client = RecordingClient(
            api="test",
            min_interval=0.0,
            raw_dir=tmp_path,
            sink=lambda row: None,
            user_agent="test",
            http_client=http_client,
        )
        ctx = ProbeContext(client=client, credentials={}, api="test")
        with pytest.raises(ConfigurationError):
            await icite_spec._p1_client(ctx)
        with pytest.raises(ConfigurationError):
            await ols_spec._short_form_iri_client(ctx)
        with pytest.raises(ConfigurationError):
            await pubtator_spec._p3_client(ctx)


def test_openalex_parent_works_subwork_expects_correct_client_outcome() -> None:
    specs = discover(only=["openalex"])
    probe = next(
        p
        for p in specs["openalex"].targeted
        if p.probe_id == "openalex.parent-works-subwork"
    )
    assert probe.expected_upstream_defect is None
    assert probe.expected_client_outcome is ClientOutcome.CLIENT_RETURNED_CORRECT
