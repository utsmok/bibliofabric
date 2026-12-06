"""Unit tests for the runner's client outcome mapping; no network access."""

from pathlib import Path

import httpx
from bibliofabric_monitor.classify import Classification, RawOutcome, RawRecord
from bibliofabric_monitor.runner import _observe_client
from bibliofabric_monitor.spec import ErrorConvention, Probe, ProbeContext
from bibliofabric_monitor.transport import RecordingClient

from bibliofabric.exceptions import APIError, ConfigurationError


def _context(tmp_path: Path) -> ProbeContext:
    client = RecordingClient(
        api="test",
        min_interval=0.0,
        raw_dir=tmp_path,
        sink=lambda row: None,
        user_agent="test",
        http_client=httpx.AsyncClient(),
    )
    return ProbeContext(client=client, credentials={}, api="test")


async def test_configuration_error_maps_to_client_guarded(tmp_path: Path) -> None:
    async def call(context: ProbeContext) -> None:
        raise ConfigurationError("page past the window")

    outcome, obs, details = await _observe_client(
        call,
        _context(tmp_path),
        RawRecord(probe=Probe.P4, error_convention=ErrorConvention.HTTP_STATUS),
        Classification(RawOutcome.INCONCLUSIVE),
    )
    assert outcome is not None and outcome.value == "client_guarded"
    assert obs is None
    assert details is not None and details["exception"] == "ConfigurationError"


async def test_response_error_maps_to_client_raised(tmp_path: Path) -> None:
    async def call(context: ProbeContext) -> None:
        raise APIError("404 from the API")

    outcome, _, details = await _observe_client(
        call,
        _context(tmp_path),
        RawRecord(probe=Probe.P5, error_convention=ErrorConvention.HTTP_STATUS),
        Classification(RawOutcome.SILENT),
    )
    assert outcome is not None and outcome.value == "client_raised"
    assert details is not None and details["exception"] == "APIError"


async def test_none_call_maps_to_client_na(tmp_path: Path) -> None:
    outcome, obs, details = await _observe_client(
        None,
        _context(tmp_path),
        RawRecord(probe=Probe.P6, error_convention=ErrorConvention.HTTP_STATUS),
        Classification(RawOutcome.NO_QUOTA_SIGNAL),
    )
    assert outcome is not None and outcome.value == "client_na"
    assert obs is None and details is None
