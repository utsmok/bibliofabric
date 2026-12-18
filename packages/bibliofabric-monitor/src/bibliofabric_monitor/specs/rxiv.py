"""The bioRxiv and medRxiv conformance battery and targeted probes.

The battery runs on the ``/details/biorxiv`` routes, the routes a harvest
uses. Rejected requests answer HTTP 200 with the reason in
``messages[0].status``, the provider's private envelope, so the battery uses
the AD_HOC_BODY convention. The routes take their arguments in the path:
there are no filter keys, no page-size parameter, and no documented cursor
window, so P2, P3, and P4 do not apply.
"""

from collections.abc import Mapping
from urllib.parse import quote

from bibliofabric.paging import Page
from bibliofabric.rxiv import Preprint, RxivClient, RxivSettings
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

BASE_URL = "https://api.biorxiv.org"
DETAILS = f"{BASE_URL}/details/biorxiv"

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200

#: Version-suffixed DOI of a live bioRxiv post, and its bare spelling
#: (both checked live before the run).
SUFFIXED_DOI = "10.1101/339747v1"
BARE_DOI = "10.1101/339747"

#: Synthetic parenthetical DOI in the shape the quirk page names. No bioRxiv
#: DOI carries parentheses, so the probe compares the two path spellings on
#: the same nonexistent DOI.
PARENTHETICAL_DOI = "10.1371/journal.pone(1)"

#: Recent window for harvesting unpublished posts.
RECENT_START = "2026-11-22"
RECENT_END = "2026-12-06"


def _body(response: RecordedResponse) -> dict:
    body = response.json()
    return body if isinstance(body, dict) else {}


def _collection(response: RecordedResponse) -> list[dict]:
    value = _body(response).get("collection")
    return (
        [item for item in value if isinstance(item, dict)]
        if isinstance(value, list)
        else []
    )


def _messages(response: RecordedResponse) -> list[dict]:
    value = _body(response).get("messages")
    return (
        [item for item in value if isinstance(item, dict)]
        if isinstance(value, list)
        else []
    )


def _status(response: RecordedResponse) -> str | None:
    messages = _messages(response)
    value = messages[0].get("status") if messages else None
    return str(value) if value is not None else None


def _count(response: RecordedResponse) -> int | None:
    return len(_collection(response))


def _ids(response: RecordedResponse) -> list[str]:
    return [str(item.get("doi")) for item in _collection(response) if item.get("doi")]


def _native_error(response: RecordedResponse) -> str | None:
    """The rejection reason in messages[0].status; 'ok' means success."""
    status = _status(response)
    if status is None or status == "ok":
        return None
    return status


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> RxivClient:
    """Build an RxivClient from the host credentials (none are needed)."""
    return RxivClient(RxivSettings(_env_file=None))


async def _page_observation(note: str, page: Page[Preprint]) -> ClientObservation:
    ids = [str(preprint.doi) for preprint in page.results]
    total = page.total
    return ClientObservation(
        count=total if isinstance(total, int) else len(ids), ids=ids, note=note
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """The client strips decorations and maps the empty answer to NotFoundError."""
    async with _client(context.credentials) as client:
        versions = await client.details.by_doi("10.1101/9999.99999")
    return ClientObservation(
        count=len(versions),
        ids=[str(version.doi) for version in versions],
        note="details.by_doi(missing)",
    )


async def _error_in_200_raw(context: ProbeContext) -> Observation:
    """Bare probe of the 200-and-reason envelope (rxiv-01)."""
    outcome = await context.client.send(
        "rxiv.error-in-200.raw",
        Req(url=f"{DETAILS}/notadate/notadate/1"),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status_code = outcome.response.status_code
    status = _status(outcome.response)
    reproduced = (
        status_code == HTTP_OK and status is not None and "yyyy-mm-dd" in status
    )
    return Observation(
        reproduced=reproduced,
        details={"status_code": status_code, "message_status": status},
    )


async def _published_sentinels_raw(context: ProbeContext) -> Observation:
    """Bare probe of the published sentinels NA, n/a, and empty (rxiv-07)."""
    outcome = await context.client.send(
        "rxiv.published-sentinels.raw",
        Req(url=f"{DETAILS}/{RECENT_START}/{RECENT_END}/1"),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    if outcome.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None, details={"status": outcome.response.status_code}
        )
    sentinels = {"na", "n/a", ""}
    records = [
        item
        for item in _collection(outcome.response)
        if item.get("doi") and str(item.get("published", "")).lower() in sentinels
    ]
    reproduced = None if not _collection(outcome.response) else bool(records)
    return Observation(
        reproduced=reproduced,
        details={
            "scanned": len(_collection(outcome.response)),
            "sentinel_dois": [str(r.get("doi")) for r in records[:10]],
        },
    )


async def _published_sentinels_client(context: ProbeContext) -> ClientObservation:
    """Preprint.published_doi maps every sentinel to None."""
    async with _client(context.credentials) as client:
        page = await client.details.recent(days=14)
    return await _page_observation("details.recent(days=14)", page)


async def _parenthetical_doi_raw(context: ProbeContext) -> Observation:
    """Bare probe of the unescaped parenthetical DOI path (rxiv-10)."""
    raw = await context.client.send(
        "rxiv.parenthetical-doi.raw",
        Req(url=f"{DETAILS}/{PARENTHETICAL_DOI}/na/json"),
    )
    encoded = await context.client.send(
        "rxiv.parenthetical-doi.encoded",
        Req(url=f"{DETAILS}/{quote(PARENTHETICAL_DOI, safe='/')}/na/json"),
    )
    if raw.response is None or encoded.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    raw_ok = raw.response.status_code == HTTP_OK and _status(raw.response) is not None
    encoded_ok = (
        encoded.response.status_code == HTTP_OK
        and _status(encoded.response) is not None
        and "not recognizable" in str(_status(encoded.response))
    )
    # The defect shows as: a parenthetical DOI derails the route parser. No
    # bioRxiv DOI carries parentheses, so both spellings answer this
    # synthetic DOI; the break is observable when the parenthetical path
    # gets a bogus date-format error instead of a DOI-based answer. If the
    # API ever handles parentheses it would answer the clean
    # not-recognizable message on both.
    raw_message = str(_status(raw.response) or "")
    derailed = "Both dates must be" in raw_message
    reproduced = derailed and not encoded_ok
    return Observation(
        reproduced=reproduced if (raw_ok or encoded_ok or derailed) else None,
        details={
            "raw_status": raw.response.status_code,
            "raw_message": _status(raw.response),
            "encoded_status": encoded.response.status_code,
            "encoded_message": _status(encoded.response),
        },
    )


async def _parenthetical_doi_client(context: ProbeContext) -> ClientObservation:
    """The client percent-escapes the DOI, so upstream answers cleanly."""
    async with _client(context.credentials) as client:
        versions = await client.details.by_doi(PARENTHETICAL_DOI)
    return ClientObservation(
        count=len(versions),
        ids=[str(version.doi) for version in versions],
        note="details.by_doi(parenthetical)",
    )


async def _suffixed_doi_raw(context: ProbeContext) -> Observation:
    """Bare probe of the rejected version-suffixed DOI (rxiv-11)."""
    suffixed = await context.client.send(
        "rxiv.version-suffixed-doi.suffixed",
        Req(url=f"{DETAILS}/{SUFFIXED_DOI}/na/json"),
    )
    bare = await context.client.send(
        "rxiv.version-suffixed-doi.bare",
        Req(url=f"{DETAILS}/{BARE_DOI}/na/json"),
    )
    if suffixed.response is None or bare.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    suffixed_message = _status(suffixed.response) or ""
    bare_records = _collection(bare.response)
    reproduced = (
        suffixed.response.status_code == HTTP_OK
        and "not recognizable" in suffixed_message
        and bare.response.status_code == HTTP_OK
        and len(bare_records) > 0
    )
    return Observation(
        reproduced=reproduced,
        details={
            "suffixed_message": suffixed_message,
            "bare_records": len(bare_records),
        },
    )


async def _suffixed_doi_client(context: ProbeContext) -> ClientObservation:
    """by_doi strips the version suffix before building the path."""
    async with _client(context.credentials) as client:
        versions = await client.details.by_doi(SUFFIXED_DOI)
    return ClientObservation(
        count=len(versions),
        ids=[str(version.doi) for version in versions],
        note="details.by_doi(suffixed)",
    )


BATTERY = ApiBattery(
    api="rxiv",
    error_convention=ErrorConvention.AD_HOC_BODY,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    # bioRxiv metadata is not CC0.
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(url=f"{DETAILS}/notadate/notadate/1"),
            client_call=None,
            notes="Invalid date values in the path; the client validates dates before sending.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=DETAILS),
            na_reason="Path-based routes; no filter parameters to misspell.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=DETAILS),
            na_reason="No page-size parameter; the routes answer a fixed 30 records per page.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=DETAILS),
            na_reason="Cursor paging has no documented window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{DETAILS}/10.1101/9999.99999/na/json"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Well-formed DOI that is not a bioRxiv post (checked live).",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=f"{DETAILS}/{RECENT_START}/{RECENT_END}/1"),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="rxiv.error-in-200",
        api="rxiv",
        item_ids=["rxiv-01"],
        description="Rejected requests answer HTTP 200 with the reason in messages[0].status.",
        expected_upstream_defect=(
            "The routes answer a rejected request with 200 and an ad hoc "
            "messages[0].status reason instead of an HTTP error status."
        ),
        raw=_error_in_200_raw,
        client=None,
    ),
    TargetedProbe(
        probe_id="rxiv.published-sentinels",
        api="rxiv",
        item_ids=["rxiv-07"],
        description="published holds the journal DOI, or NA, n/a, or empty, for unpublished posts.",
        expected_upstream_defect=(
            "The published field mixes DOI values with sentinel strings that a "
            "consumer stores as a DOI."
        ),
        # Live check: the client's Preprint model raised ValidationError while
        # parsing the details page, so the observed client outcome is a raise.
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
        raw=_published_sentinels_raw,
        client=_published_sentinels_client,
    ),
    TargetedProbe(
        probe_id="rxiv.parenthetical-doi",
        api="rxiv",
        item_ids=["rxiv-10"],
        description="A DOI with parentheses breaks the upstream path; only percent-encoded DOIs are answered.",
        expected_upstream_defect=(
            "The unescaped parenthetical spelling breaks the route while the "
            "percent-encoded spelling gets the clean not-recognizable answer."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
        raw=_parenthetical_doi_raw,
        client=_parenthetical_doi_client,
    ),
    TargetedProbe(
        probe_id="rxiv.version-suffixed-doi",
        api="rxiv",
        item_ids=["rxiv-11"],
        description="The details route rejects the version-suffixed DOI the content pages publish.",
        expected_upstream_defect=(
            "10.1101/339747v1 answers DOI not recognizable while the bare DOI "
            "answers the record."
        ),
        # Live check: the client does not strip the suffix, so by_doi() raises
        # NotFoundError for 10.1101/339747v1 while the bare DOI resolves.
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
        raw=_suffixed_doi_raw,
        client=_suffixed_doi_client,
    ),
]
