"""The Mendeley Data public API conformance battery and targeted probes.

Mendeley Data's anonymous JSON API at ``https://data.mendeley.com/public-api``
serves single-dataset lookups and related resources with no public search or
list route. Errors arrive inside HTTP 200 JSON bodies (such as
``{"error": 404}``), so the convention is AD_HOC_BODY. Dataset metadata carries
mixed licenses, so body excerpts stay off.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.mendeleydata import MendeleyDataClient, MendeleyDataSettings
from bibliofabric.mendeleydata.dialect import MENDELEY_DATA_API_BASE_URL
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
    ApiBattery,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Observation,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
    status_unobserved,
)
from bibliofabric_monitor.transport import RecordedResponse

DATASETS_URL = f"{MENDELEY_DATA_API_BASE_URL}/datasets"

#: Known public dataset id (DOI 10.17632/2ysyhzww6t).
EXAMPLE_DATASET_ID = "2ysyhzww6t"
#: Syntactically valid dataset id that does not exist.
MISSING_DATASET_ID = "0000000000"

HTTP_OK = 200


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    body = _body(response)
    if "error" in body:
        return 0
    if body.get("id") is not None:
        return 1
    return None


def _ids(response: RecordedResponse) -> list[str]:
    body = _body(response)
    if body.get("id") is not None:
        return [str(body["id"])]
    return []


def _native_error(response: RecordedResponse) -> str | None:
    body = _body(response)
    error = body.get("error")
    if error is None:
        return None
    if isinstance(error, dict):
        status = error.get("status")
        message = error.get("message")
        return f"{status}: {message}".strip(": ")
    return str(error)


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> MendeleyDataClient:
    return MendeleyDataClient(
        MendeleyDataSettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        dataset = await client.datasets.get(MISSING_DATASET_ID)
    return ClientObservation(
        count=1,
        ids=[str(dataset.id)] if dataset.id is not None else [],
        note=f"datasets.get({MISSING_DATASET_ID!r})",
    )


async def _error_in_200_raw(context: ProbeContext) -> Observation:
    """Verify missing dataset lookup returns HTTP 200 with an error JSON field."""
    outcome = await context.client.send(
        "mendeleydata.error-in-200-body.raw",
        Req(url=f"{DATASETS_URL}/{MISSING_DATASET_ID}"),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    if status_unobserved(status):
        return Observation(reproduced=None, details={"status": status})
    error = _native_error(outcome.response)
    return Observation(
        reproduced=status == HTTP_OK and error is not None,
        details={"status": status, "has_error_field": error is not None},
    )


BATTERY = ApiBattery(
    api="mendeleydata",
    error_convention=ErrorConvention.AD_HOC_BODY,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(url=f"{DATASETS_URL}/{EXAMPLE_DATASET_ID}"),
            na_reason="The anonymous Mendeley Data public API has no search or list "
            "route with typed filter parameters.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=f"{DATASETS_URL}/{EXAMPLE_DATASET_ID}"),
            na_reason="The anonymous Mendeley Data public API has no filtered search "
            "route whose filter key can be misspelled.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=f"{DATASETS_URL}/{EXAMPLE_DATASET_ID}"),
            na_reason="The anonymous Mendeley Data public API has no paged list route "
            "with a page-size parameter.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=f"{DATASETS_URL}/{EXAMPLE_DATASET_ID}"),
            na_reason="The anonymous Mendeley Data public API has no offset paging window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{DATASETS_URL}/{MISSING_DATASET_ID}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Nonexistent dataset id; upstream answers HTTP 200 with an error body "
            "and the client raises NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=f"{DATASETS_URL}/{EXAMPLE_DATASET_ID}"),
            notes="Descriptive: quota headers on an ordinary 200 dataset read.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="mendeleydata.error-in-200-body",
        api="mendeleydata",
        description="GET /public-api/datasets/{missing_id} answers HTTP 200 with "
        "a JSON error envelope instead of HTTP 404.",
        expected_upstream_defect=(
            "Callers checking only HTTP status treat a missing dataset as a 200 success."
        ),
        raw=_error_in_200_raw,
        client=_p5_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
]
