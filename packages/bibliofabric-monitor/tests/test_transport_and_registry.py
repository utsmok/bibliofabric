"""Unit tests for transport helpers and spec discovery; no network access."""

import email.utils
import time
from pathlib import Path

import httpx

from bibliofabric_monitor.registry import discover, excluded_apis
from bibliofabric_monitor.spec import Req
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
