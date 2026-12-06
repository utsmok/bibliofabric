"""The DOI System proxy (doi.org) conformance battery.

The proxy is a lookup service: it serves handle records
(``/api/handles/{doi}``), registration agencies (``/ra/{doi}``), and
redirects, and has no listing, filter, or paging parameters, so P1 to
P4 do not apply. It reports errors by status (404 for a handle it does
not know), so the convention is HTTP_STATUS and ``native_error`` always
reports None. A handle answer carries ``responseCode``, ``handle``, and
``values``; ``responseCode`` 1 means success and 200 means values not
found. The proxy publishes no rate limit and no quota headers, and the
handle data carries no CC0 statement, so the run keeps no body
excerpts.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.doi import DoiClient
from bibliofabric.doi.config import DoiSettings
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

BASE_URL = "https://doi.org"
HANDLES = f"{BASE_URL}/api/handles"

#: The demo DOI of the DOI handbook, registered under prefix 10.1000.
KNOWN_DOI = "10.1000/202"
#: A syntactically valid handle under the registered 10.1000 prefix that
#: no agency has registered, verified live against doi.org (404).
MISSING_DOI = "10.1000/monitor-nonexistent"

#: Handle responseCode 1 means success; 200 means values not found.
RESPONSE_CODE_SUCCESS = 1
RESPONSE_CODE_NO_VALUES = 200

HTTP_OK = 200


def _client(credentials: Mapping[str, str]) -> DoiClient:
    """Build a DoiClient; the proxy needs no credentials."""
    del credentials
    return DoiClient(DoiSettings(_env_file=None))


def _body(response: RecordedResponse) -> dict[str, Any]:
    body = response.json()
    return body if isinstance(body, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    """Return the number of handle values; an empty record reports zero."""
    record = _body(response)
    values = record.get("values")
    if record.get("responseCode") == RESPONSE_CODE_NO_VALUES:
        return 0
    return len(values) if isinstance(values, list) else None


def _ids(response: RecordedResponse) -> list[str]:
    values = _body(response).get("values", [])
    return [
        str(value.get("index"))
        for value in values
        if isinstance(value, dict) and value.get("index") is not None
    ]


def _native_error(response: RecordedResponse) -> None:
    """The proxy reports errors by status, not in a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> None:
    """The handle API has no paging."""
    return


def _has_next_link(response: RecordedResponse) -> bool:
    """The handle API has no paging."""
    return False


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.handle(MISSING_DOI)
    return ClientObservation(
        count=len(record.values),
        ids=[str(value.index) for value in record.values[:10]],
        note=f"handle({MISSING_DOI!r})",
    )


BATTERY = ApiBattery(
    api="doi",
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
            request=Req(url=f"{HANDLES}/{KNOWN_DOI}"),
            na_reason="the proxy serves lookups only; it has no filter "
            "parameters, so no typed filter can take an invalid value",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=f"{HANDLES}/{KNOWN_DOI}"),
            na_reason="the proxy serves lookups only; it has no filter keys to "
            "misspell",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=f"{HANDLES}/{KNOWN_DOI}"),
            na_reason="the proxy serves lookups only; there is no page size to "
            "oversize",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=f"{HANDLES}/{KNOWN_DOI}"),
            na_reason="the proxy serves lookups only; there is no paging window",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{HANDLES}/{MISSING_DOI}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Syntactically valid handle under the registered 10.1000 "
            "prefix that no agency has registered; the live route answers 404 "
            "with responseCode 100.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=f"{HANDLES}/{KNOWN_DOI}"),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)


async def _send(context: ProbeContext, ref: str, req: Req) -> RecordedResponse:
    outcome = await context.client.send(ref, req)
    if outcome.response is None:
        raise RuntimeError("transport_error")
    return outcome.response


async def _ra_missing_doi_raw(context: ProbeContext) -> Observation:
    """Bare probe of /ra/ answering HTTP 200 with a status for an unknown DOI."""
    response = await _send(
        context,
        "doi.ra-missing-doi.raw",
        Req(url=f"{BASE_URL}/ra/10.9999%2Fzzzz"),
    )
    entries = response.json() if response.status_code == HTTP_OK else []
    status = entries[0].get("status") if isinstance(entries, list) and entries else None
    reproduced = None
    if response.status_code == HTTP_OK and isinstance(entries, list) and entries:
        reproduced = bool(status and "does not exist" in str(status))
    return Observation(
        reproduced=reproduced,
        details={"status_code": response.status_code, "entry_status": status},
    )


async def _ra_missing_doi_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        answer = await client.agency("10.9999/zzzz")
    return ClientObservation(
        count=1,
        returned_silent=bool(answer.status and "does not exist" in str(answer.status)),
        ids=[answer.doi],
        note=f"agency('10.9999/zzzz') returned status={answer.status!r}",
    )


async def _ra_prefix_only_raw(context: ProbeContext) -> Observation:
    """Bare probe of /ra/10.7334 answering an RA for a prefix-only string."""
    response = await _send(
        context, "doi.ra-prefix-only.raw", Req(url=f"{BASE_URL}/ra/10.7334")
    )
    entries = response.json() if response.status_code == HTTP_OK else []
    agency = entries[0].get("RA") if isinstance(entries, list) and entries else None
    reproduced = None
    if response.status_code == HTTP_OK and isinstance(entries, list) and entries:
        reproduced = bool(agency)
    return Observation(
        reproduced=reproduced,
        details={"status_code": response.status_code, "agency": agency},
    )


async def _ra_prefix_only_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        answer = await client.agency("10.7334")
    return ClientObservation(
        count=1,
        returned_silent=bool(answer.agency),
        ids=[answer.doi],
        note=f"agency('10.7334') returned RA={answer.agency!r}",
    )


TARGETED = [
    TargetedProbe(
        probe_id="doi.ra-error-in-200",
        api="doi",
        item_ids=["doi-01"],
        description=(
            "/ra/ answers HTTP 200 for every lookup; unknown DOIs carry "
            "status DOI does not exist, malformed strings status Invalid DOI."
        ),
        expected_upstream_defect=(
            "An unknown DOI answers 200 with a status string instead of an "
            "error status, so a status-only client reads it as a valid "
            "agency answer."
        ),
        raw=_ra_missing_doi_raw,
        client=_ra_missing_doi_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="doi.ra-prefix-only",
        api="doi",
        item_ids=["doi-02"],
        description=(
            "Prefix-only strings are accepted: /ra/10.7334 answers RA "
            "Crossref as if it were a DOI."
        ),
        expected_upstream_defect=(
            "A string that is not a DOI name gets a registration agency "
            "answer at HTTP 200."
        ),
        raw=_ra_prefix_only_raw,
        client=_ra_prefix_only_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
]
