"""The GLEIF conformance battery and targeted probes.

The GLEIF API reports errors by HTTP status with JSON:API error bodies
(400 for an unknown parameter or filter key, 404 for a missing record),
so the convention is HTTP_STATUS and ``native_error`` always reports
None. List answers carry totals in ``meta.pagination.total``, the
applied page size in ``meta.pagination.perPage``, and a next link in
``links.next``; paging is ``page[number]`` and ``page[size]`` with a
documented maximum of 200, and ``page[cursor]`` answers 500. GLEIF
publishes its LEI data under CC0, so the run may keep short body
excerpts.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.gleif import GleifClient, LeiRecordFilters
from bibliofabric.gleif.config import GleifSettings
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
)
from bibliofabric_monitor.transport import RecordedResponse

BASE_URL = "https://api.gleif.org/api/v1"
LEI_RECORDS = f"{BASE_URL}/lei-records"
REGISTRATION_AGENTS = f"{BASE_URL}/registration-agents"

#: GLEIF documents page[size] 1 to 200 with the default at 15.
DOCUMENTED_PAGE_SIZE_MAX = 200
#: The all-zero lei value GLEIF reports for registration agents that are
#: not themselves LEI holders.
ALL_ZERO_LEI = "0" * 20
#: A checksum-valid LEI with no record, verified live against
#: api.gleif.org (404 with an HTML body).
MISSING_LEI = "98760000000000000050"

HTTP_OK = 200


def _client(credentials: Mapping[str, str]) -> GleifClient:
    """Build a GleifClient; the API needs no credentials."""
    del credentials
    return GleifClient(GleifSettings(_env_file=None))


def _body(response: RecordedResponse) -> dict[str, Any]:
    body = response.json()
    return body if isinstance(body, dict) else {}


def _pagination(response: RecordedResponse) -> dict[str, Any]:
    value = _body(response).get("meta", {}).get("pagination")
    return value if isinstance(value, dict) else {}


def _data(response: RecordedResponse) -> list[Any]:
    value = _body(response).get("data")
    return value if isinstance(value, list) else []


def _count(response: RecordedResponse) -> int | None:
    """Return ``meta.pagination.total``; other members report no total."""
    value = _pagination(response).get("total")
    if isinstance(value, int):
        return value
    records = _data(response)
    return len(records) if records else None


def _ids(response: RecordedResponse) -> list[str]:
    return [
        str(item.get("id"))
        for item in _data(response)
        if isinstance(item, dict) and item.get("id")
    ]


def _native_error(response: RecordedResponse) -> None:
    """GLEIF reports errors by status, not in a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    value = _pagination(response).get("perPage")
    return value if isinstance(value, int) else None


def _has_next_link(response: RecordedResponse) -> bool:
    links = _body(response).get("links", {})
    return links.get("next") is not None


async def _page_observation(note: str, page: Any) -> ClientObservation:
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(record.id) for record in page.results[:10]],
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.lei_records.search(
            LeiRecordFilters(category="bogus"), page_size=1
        )
    return await _page_observation(
        "lei_records.search(LeiRecordFilters(category='bogus'), page_size=1)", page
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.lei_records.search(
            LeiRecordFilters(category="FUND"), page_size=1
        )
    return await _page_observation(
        "lei_records.search(LeiRecordFilters(category='FUND'), page_size=1)", page
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.lei_records.search(page_size=2000)
    return await _page_observation(
        "lei_records.search(page_size=2000); the client clamps page_size to 200",
        page,
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.lei_records.get(MISSING_LEI)
    return ClientObservation(
        count=1, ids=[str(record.id)], note=f"lei_records.get({MISSING_LEI!r})"
    )


BATTERY = ApiBattery(
    api="gleif",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    license_allows_excerpt=True,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=LEI_RECORDS,
                params={"filter[entity.category]": "bogus", "page[size]": "1"},
            ),
            baselines={"unfiltered": Req(url=LEI_RECORDS, params={"page[size]": "1"})},
            client_call=_p1_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Invalid value for a typed filter (entity.category is an "
            "enum: FUND, BRANCH, GENERAL, and more); the live route answers "
            "400 with the allowed values.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=LEI_RECORDS,
                params={"filter[entitiy.category]": "FUND"},
            ),
            baselines={
                "unfiltered": Req(url=LEI_RECORDS, params={"page[size]": "1"}),
                "filtered": Req(
                    url=LEI_RECORDS,
                    params={"filter[entity.category]": "FUND", "page[size]": "1"},
                ),
            },
            client_call=_p2_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="Typo of a real filter key; the live route answers 400 with "
            "'Filter should contain only allowed values.' The client spells "
            "the key correctly, so its equivalent call succeeds.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=LEI_RECORDS, params={"page[size]": "2000"}),
            requested_size=2000,
            documented_max=DOCUMENTED_PAGE_SIZE_MAX,
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="Ten times the documented page[size] maximum of 200, on the "
            "unfiltered record list whose total exceeds the request; the live "
            "route answers 400.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=LEI_RECORDS, params={"page[size]": "200"}),
            na_reason="paging is page[number] over the whole corpus; GLEIF "
            "documents no window beyond the end of the result set",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{LEI_RECORDS}/{MISSING_LEI}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Checksum-valid LEI with no record; the live route answers 404.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=LEI_RECORDS, params={"page[size]": "1"}),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)


async def _send(context: ProbeContext, ref: str, req: Req) -> RecordedResponse:
    outcome = await context.client.send(ref, req)
    if outcome.response is None:
        raise RuntimeError("transport_error")
    return outcome.response


async def _agent_zero_lei_raw(context: ProbeContext) -> Observation:
    """Bare probe of registration agents reporting the all-zero lei placeholder."""
    response = await _send(
        context,
        "gleif.agent-zero-lei.raw",
        Req(url=REGISTRATION_AGENTS, params={"page[size]": "200"}),
    )
    records = _data(response)
    zero = 0
    checked = 0
    for record in records:
        attributes = record.get("attributes", {}) if isinstance(record, dict) else {}
        lei = attributes.get("lei")
        if lei is not None:
            checked += 1
            if lei == ALL_ZERO_LEI:
                zero += 1
    reproduced = None
    if response.status_code == HTTP_OK and records:
        reproduced = zero > 0
    return Observation(
        reproduced=reproduced,
        details={
            "status": response.status_code,
            "agents": len(records),
            "with_lei": checked,
            "all_zero": zero,
        },
    )


TARGETED = [
    TargetedProbe(
        probe_id="gleif.agent-zero-lei",
        api="gleif",
        item_ids=["gleif-09"],
        description=(
            "A registration agent that is not itself an LEI holder reports "
            "lei as the all-zero placeholder 00000000000000000000."
        ),
        expected_upstream_defect=(
            "The registration-agents collection carries agent entries whose "
            "lei is the all-zero string, which passes no LEI format check "
            "yet looks like a real identifier. The coded recipe points at "
            "the registration agent entries of the LEI records; live, those "
            "entries are their own collection at /registration-agents, "
            "which the probe scans."
        ),
        expected_client_outcome=None,
        raw=_agent_zero_lei_raw,
    ),
]
