"""Unit tests for transport helpers and spec discovery; no network access."""

import email.utils
import time

from bibliofabric_monitor.registry import discover, excluded_apis
from bibliofabric_monitor.transport import _retry_after_seconds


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
