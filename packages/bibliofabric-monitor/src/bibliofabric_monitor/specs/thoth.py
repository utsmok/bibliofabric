"""The Thoth Open Metadata GraphQL conformance battery and targeted probes.

Thoth serves open-access book metadata via GraphQL at
``https://api.thoth.pub/graphql`` without credentials. Errors arrive inside
HTTP 200 JSON responses under ``errors``, so the battery uses
``ErrorConvention.GRAPHQL``. Works carry varied Creative Commons licenses, so
body excerpts stay off.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.thoth import ThothClient, ThothSettings
from bibliofabric.thoth.dialect import THOTH_API_BASE_URL, THOTH_GRAPHQL_PATH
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

GRAPHQL_URL = f"{THOTH_API_BASE_URL}{THOTH_GRAPHQL_PATH}"

#: Syntactically valid UUID that does not exist in Thoth.
MISSING_WORK_ID = "00000000-0000-0000-0000-000000000000"

HTTP_OK = 200

_WORKS_LIST_QUERY = (
    "query($limit: Int, $offset: Int, $licenseIsOpen: Boolean) {"
    " works(limit: $limit, offset: $offset, licenseIsOpen: $licenseIsOpen)"
    " { workId } }"
)
_WORK_COUNT_QUERY = (
    "query($licenseIsOpen: Boolean) { workCount(licenseIsOpen: $licenseIsOpen) }"
)
_WORK_BY_ID_QUERY = "query($id: Uuid!) { work(workId: $id) { workId } }"


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    data = _body(response).get("data")
    if not isinstance(data, dict):
        return None
    if isinstance(data.get("workCount"), int):
        return data["workCount"]
    works = data.get("works")
    if isinstance(works, list):
        return len(works)
    if "work" in data:
        return 1 if data["work"] is not None else 0
    return None


def _ids(response: RecordedResponse) -> list[str]:
    data = _body(response).get("data")
    if not isinstance(data, dict):
        return []
    works = data.get("works")
    if isinstance(works, list):
        return [
            str(item["workId"])
            for item in works
            if isinstance(item, dict) and item.get("workId") is not None
        ]
    work = data.get("work")
    if isinstance(work, dict) and work.get("workId") is not None:
        return [str(work["workId"])]
    return []


def _native_error(response: RecordedResponse) -> str | None:
    errors = _body(response).get("errors")
    if not isinstance(errors, list) or not errors:
        return None
    messages = [
        str(err.get("message", err)) if isinstance(err, dict) else str(err)
        for err in errors
    ]
    return "; ".join(messages) or None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> ThothClient:
    return ThothClient(
        ThothSettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        work = await client.works.get(MISSING_WORK_ID)
    return ClientObservation(
        count=1,
        ids=[str(work.work_id)] if work.work_id is not None else [],
        note=f"works.get({MISSING_WORK_ID!r})",
    )


async def _missing_work_graphql_error_raw(context: ProbeContext) -> Observation:
    """Verify unknown work UUID returns HTTP 200 with GraphQL errors instead of null."""
    outcome = await context.client.send(
        "thoth.missing-work-graphql-error.raw",
        Req(
            url=GRAPHQL_URL,
            method="POST",
            json={"query": _WORK_BY_ID_QUERY, "variables": {"id": MISSING_WORK_ID}},
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    if status_unobserved(status):
        return Observation(reproduced=None, details={"status": status})
    err = _native_error(outcome.response)
    return Observation(
        reproduced=status == HTTP_OK
        and bool(err and "no record was found" in err.lower()),
        details={"status": status, "has_errors": err is not None},
    )


BATTERY = ApiBattery(
    api="thoth",
    error_convention=ErrorConvention.GRAPHQL,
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
            request=Req(
                url=GRAPHQL_URL,
                method="POST",
                json={
                    "query": _WORK_COUNT_QUERY,
                    "variables": {"licenseIsOpen": "notabool"},
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=GRAPHQL_URL,
                    method="POST",
                    json={"query": _WORK_COUNT_QUERY, "variables": {}},
                )
            },
            notes="Invalid boolean variable value for licenseIsOpen on GraphQL workCount.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=GRAPHQL_URL,
                method="POST",
                json={
                    "query": "{ workCount(licenseIsOpn: true) }",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=GRAPHQL_URL,
                    method="POST",
                    json={"query": _WORK_COUNT_QUERY, "variables": {}},
                ),
                "filtered": Req(
                    url=GRAPHQL_URL,
                    method="POST",
                    json={
                        "query": _WORK_COUNT_QUERY,
                        "variables": {"licenseIsOpen": True},
                    },
                ),
            },
            notes="Misspelled GraphQL argument licenseIsOpn instead of licenseIsOpen.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=GRAPHQL_URL,
                method="POST",
                json={
                    "query": _WORKS_LIST_QUERY,
                    "variables": {"limit": 1000, "offset": 0},
                },
            ),
            requested_size=1000,
            documented_max=100,
            notes="Large limit request on GraphQL works query.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=GRAPHQL_URL,
                method="POST",
                json={
                    "query": _WORKS_LIST_QUERY,
                    "variables": {"limit": 5, "offset": 0},
                },
            ),
            na_reason="Thoth GraphQL documents no offset window cap on works().",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=GRAPHQL_URL,
                method="POST",
                json={"query": _WORK_BY_ID_QUERY, "variables": {"id": MISSING_WORK_ID}},
            ),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Nonexistent Thoth work UUID; GraphQL answers errors[] and client raises NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=GRAPHQL_URL,
                method="POST",
                json={"query": _WORK_COUNT_QUERY, "variables": {}},
            ),
            notes="Descriptive: quota headers on an ordinary 200 GraphQL workCount query.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="thoth.missing-work-graphql-error",
        api="thoth",
        description="Looking up an unknown work UUID returns HTTP 200 with a "
        "GraphQL errors array ('No record was found') rather than null data.",
        expected_upstream_defect=(
            "Callers expecting a nullable work field receive a GraphQL error "
            "instead of data.work == null."
        ),
        raw=_missing_work_graphql_error_raw,
        client=_p5_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
]
