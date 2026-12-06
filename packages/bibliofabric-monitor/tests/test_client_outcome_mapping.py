"""Unit tests for the runner's client outcome mapping; no network access."""

from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest

from bibliofabric.exceptions import APIError, ConfigurationError
from bibliofabric_monitor.classify import (
    Classification,
    ClientOutcome,
    RawOutcome,
    RawRecord,
)
from bibliofabric_monitor.runner import _observe_client
from bibliofabric_monitor.spec import (
    ClientObservation,
    ErrorConvention,
    Probe,
    ProbeContext,
)
from bibliofabric_monitor.transport import RecordingClient


@pytest.fixture
async def probe_context(tmp_path: Path) -> AsyncIterator[ProbeContext]:
    http_client = httpx.AsyncClient()
    client = RecordingClient(
        api="test",
        min_interval=0.0,
        raw_dir=tmp_path,
        sink=lambda row: None,
        user_agent="test",
        http_client=http_client,
    )
    try:
        yield ProbeContext(client=client, credentials={}, api="test")
    finally:
        await http_client.aclose()


async def test_configuration_error_maps_to_client_guarded(
    probe_context: ProbeContext,
) -> None:
    async def call(context: ProbeContext) -> ClientObservation:
        raise ConfigurationError("page past the window")

    outcome, obs, details = await _observe_client(
        call,
        probe_context,
        RawRecord(probe=Probe.P4, error_convention=ErrorConvention.HTTP_STATUS),
        Classification(RawOutcome.INCONCLUSIVE),
    )
    assert outcome is ClientOutcome.CLIENT_GUARDED
    assert obs is None
    assert details is not None and details["exception"] == "ConfigurationError"


async def test_response_error_maps_to_client_raised(
    probe_context: ProbeContext,
) -> None:
    async def call(context: ProbeContext) -> ClientObservation:
        raise APIError("404 from https://api.example.org?api_key=secret-value")

    outcome, _, details = await _observe_client(
        call,
        probe_context,
        RawRecord(probe=Probe.P5, error_convention=ErrorConvention.HTTP_STATUS),
        Classification(RawOutcome.SILENT),
    )
    assert outcome is ClientOutcome.CLIENT_RAISED
    assert details is not None and details["exception"] == "APIError"
    assert "secret-value" not in details["message"]


async def test_none_call_maps_to_client_na(probe_context: ProbeContext) -> None:
    outcome, obs, details = await _observe_client(
        None,
        probe_context,
        RawRecord(probe=Probe.P6, error_convention=ErrorConvention.HTTP_STATUS),
        Classification(RawOutcome.NO_QUOTA_SIGNAL),
    )
    assert outcome is ClientOutcome.CLIENT_NA
    assert obs is None and details is None


async def test_returned_silent_flag_propagates_through_observe_client(
    probe_context: ProbeContext,
) -> None:
    async def call(context: ProbeContext) -> ClientObservation:
        return ClientObservation(count=10, returned_silent=True)

    outcome, obs, _ = await _observe_client(
        call,
        probe_context,
        RawRecord(probe=Probe.P1, error_convention=ErrorConvention.AD_HOC_BODY),
        Classification(RawOutcome.SILENT),
    )
    assert outcome is ClientOutcome.CLIENT_RETURNED_SILENT
    assert obs is not None and obs.returned_silent is True
