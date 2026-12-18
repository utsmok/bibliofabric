"""The Identifiers.org conformance battery and targeted probes.

Identifiers.org splits into a resolver host and a registry host; the
battery runs on the registry browse route
(``registry.api.identifiers.org/restApi/namespaces``). Registry answers
are HAL envelopes with ``page`` (``size``, ``totalElements``,
``totalPages``, ``number``) and a ``next`` link, and Spring omits
``_embedded`` when a page is empty. Errors travel by HTTP status with a
``{"apiVersion", "errorMessage", "payload"}`` body (400 for an
unresolvable curie on the resolver, 404 for a missing registry record),
so the convention is HTTP_STATUS. No page documents a rate limit, and
no CC0 statement covers the registry data, so the run keeps no body
excerpts.
"""

import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from bibliofabric.identifiersdotorg import IdentifiersDotOrgClient
from bibliofabric.identifiersdotorg.config import IdentifiersDotOrgSettings
from bibliofabric.identifiersdotorg.dialect import REGISTRY_API_BASE_URL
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

NAMESPACES = f"{REGISTRY_API_BASE_URL}/restApi/namespaces"
RESOLVER_BASE = "https://resolver.api.identifiers.org"
RESOLVER_DATASET = f"{REGISTRY_API_BASE_URL}/resolutionApi/getResolverDataset"

#: The registry route pages from 0; Spring caps the applied size and the
#: bibliofabric client iterates at 1000.
DOCUMENTED_PAGE_SIZE_MAX = 1000
#: A namespace prefix that no namespace claims, for the resolver lookup.
MISSING_CURIE = "taxonomy:zzzzzzzzz"

HTTP_OK = 200


def _client(credentials: Mapping[str, str]) -> IdentifiersDotOrgClient:
    """Build an IdentifiersDotOrgClient; both hosts need no credentials."""
    del credentials
    return IdentifiersDotOrgClient(IdentifiersDotOrgSettings(_env_file=None))


def _body(response: RecordedResponse) -> dict[str, Any]:
    body = response.json()
    return body if isinstance(body, dict) else {}


def _page_block(response: RecordedResponse) -> dict[str, Any]:
    value = _body(response).get("page")
    return value if isinstance(value, dict) else {}


def _namespaces(response: RecordedResponse) -> list[Any]:
    embedded = _body(response).get("_embedded", {}).get("namespaces", [])
    return embedded if isinstance(embedded, list) else []


def _count(response: RecordedResponse) -> int | None:
    """Return ``page.totalElements``; the resolver answers carry none."""
    value = _page_block(response).get("totalElements")
    if isinstance(value, int):
        return value
    records = _namespaces(response)
    return len(records) if records else None


def _ids(response: RecordedResponse) -> list[str]:
    return [
        str(item.get("prefix"))
        for item in _namespaces(response)
        if isinstance(item, dict) and item.get("prefix")
    ]


def _native_error(response: RecordedResponse) -> None:
    """The envelope errors arrive with 4xx statuses, not inside a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    value = _page_block(response).get("size")
    return value if isinstance(value, int) else None


def _has_next_link(response: RecordedResponse) -> bool:
    links = _body(response).get("_links", {})
    return links.get("next") is not None


async def _page_observation(
    note: str, page: Any, *, returned_silent: bool | None = None
) -> ClientObservation:
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        returned_silent=returned_silent,
        ids=[str(record.prefix) for record in page.results[:10]],
        note=note,
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.namespaces.search(params={"page": 0, "siez": 5})
    return await _page_observation(
        "namespaces.search(params={'page': 0, 'siez': 5})", page
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.namespaces.search(page_size=10000)
    return await _page_observation(
        "namespaces.search(page_size=10000); the client clamps page_size to 1000",
        page,
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.namespaces.search(page=9999, page_size=5)
    return await _page_observation("namespaces.search(page=9999, page_size=5)", page)


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        resolved = await client.resolve(MISSING_CURIE)
    return ClientObservation(
        count=len(resolved),
        ids=[
            str(entry.namespace) if hasattr(entry, "namespace") else ""
            for entry in resolved[:10]
        ],
        note=f"resolve({MISSING_CURIE!r})",
    )


BATTERY = ApiBattery(
    api="identifiersdotorg",
    error_convention=ErrorConvention.HTTP_STATUS,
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
            request=Req(url=NAMESPACES, params={"page": "0", "size": "5"}),
            na_reason="the registry collections take paging and sorting only; "
            "there is no typed filter parameter to give an invalid value",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=NAMESPACES, params={"page": "0", "siez": "5"}),
            baselines={"unfiltered": Req(url=NAMESPACES, params={"page": "0"})},
            client_call=_p2_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
            notes="Typo of the size parameter; a Spring collection that "
            "ignores it answers the default page, and the totalElements "
            "count stays the same either way.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=NAMESPACES, params={"page": "0", "size": "10000"}),
            requested_size=10000,
            documented_max=DOCUMENTED_PAGE_SIZE_MAX,
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="Ten times the size the client iterates with (1000), on the "
            "namespace collection whose total is far below the request.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=NAMESPACES, params={"page": "9999", "size": "5"}),
            baselines={
                "first_page": Req(url=NAMESPACES, params={"page": "0", "size": "5"}),
            },
            client_call=_p4_client,
            notes="A page far past the end of the 869-namespace collection; "
            "the API documents no window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{RESOLVER_BASE}/{MISSING_CURIE}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="A curie whose namespace pattern rejects the local id; the "
            "live resolver answers 400 with an errorMessage envelope, and "
            "the client maps that to NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=NAMESPACES, params={"page": "0", "size": "5"}),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)


async def _send(context: ProbeContext, ref: str, req: Req) -> RecordedResponse:
    outcome = await context.client.send(ref, req)
    if outcome.response is None:
        raise RuntimeError("transport_error")
    return outcome.response


async def _negative_page_raw(context: ProbeContext) -> Observation:
    """Bare probe of page=-1 answering the first page."""
    response = await _send(
        context,
        "identifiersdotorg.negative-page.raw",
        Req(url=NAMESPACES, params={"page": "-1", "size": "5"}),
    )
    number = _page_block(response).get("number")
    reproduced = None
    if response.status_code == HTTP_OK and isinstance(number, int):
        reproduced = number == 0 and bool(_namespaces(response))
    return Observation(
        reproduced=reproduced,
        details={
            "status": response.status_code,
            "requested_page": -1,
            "page_number": number,
            "records": len(_namespaces(response)),
        },
    )


async def _negative_page_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.namespaces.search(params={"page": -1, "size": 5})
    return await _page_observation(
        "namespaces.search(params={'page': -1, 'size': 5})",
        page,
        returned_silent=bool(page.results),
    )


async def _curator_review_raw(context: ProbeContext) -> Observation:
    """Bare probe of the resolver dataset carrying the CURATOR_REVIEW placeholder."""
    response = await _send(
        context, "identifiersdotorg.curator-review.raw", Req(url=RESOLVER_DATASET)
    )
    reproduced = None
    if response.status_code == HTTP_OK:
        reproduced = "CURATOR_REVIEW" in response.text()
    return Observation(
        reproduced=reproduced,
        details={"status": response.status_code, "bytes": len(response.body)},
    )


async def _curator_review_client(context: ProbeContext) -> ClientObservation:
    with tempfile.TemporaryDirectory() as workdir:
        dest = Path(workdir) / "resolver-dataset.json"
        async with _client(context.credentials) as client:
            await client.download_resolver_dataset(dest)
        hits = Path(dest).read_text(encoding="utf-8").count("CURATOR_REVIEW")
    return ClientObservation(
        count=hits,
        note=f"download_resolver_dataset wrote the dataset; CURATOR_REVIEW occurs {hits} times",
    )


TARGETED = [
    TargetedProbe(
        probe_id="identifiersdotorg.negative-page",
        api="identifiersdotorg",
        item_ids=["identifiersdotorg-07"],
        description=(
            "page=-1 is silently ignored and delivers the first page with "
            "page.number 0."
        ),
        expected_upstream_defect=(
            "The collection answers HTTP 200 with first-page content, so a "
            "caller asking for the last page silently gets the first."
        ),
        raw=_negative_page_raw,
        client=_negative_page_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="identifiersdotorg.curator-review",
        api="identifiersdotorg",
        item_ids=["identifiersdotorg-10"],
        description=(
            "Nested institution fields may hold the placeholder string "
            "CURATOR_REVIEW instead of a real value."
        ),
        expected_upstream_defect=(
            "The resolver dataset, which is the practical bulk export, "
            "carries the literal CURATOR_REVIEW string in institution "
            "fields."
        ),
        raw=_curator_review_raw,
        client=_curator_review_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
]
