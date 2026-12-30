"""The NIH iCite conformance battery and targeted probes.

The battery runs on ``https://icite.od.nih.gov/api/pubs``, the single route
of the NIH iCite API. iCite has no search, paging, or page-size parameters,
so P3 and P4 are marked not applicable. Malformed PMIDs (P1) and misspelled
filter keys (P2) silently fall back to the first 1,000 records ordered by
PMID, and unknown PMIDs (P5) answer HTTP 200 with ``{"data": []}``. Errors
arrive with HTTP statuses (for example 413 on oversized request lines), so
the convention is HTTP_STATUS. No credentials are needed; excerpts stay off.
"""

from collections.abc import Mapping

from bibliofabric.icite import ICiteClient, ICiteSettings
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

BASE_URL = "https://icite.od.nih.gov/api"
PUBS_URL = f"{BASE_URL}/pubs"

#: A well-known PubMed ID present in iCite.
KNOWN_PMID = "23456789"
#: A syntactically valid PMID that does not exist in iCite.
MISSING_PMID = "999999999"

#: Size of the unfiltered dump iCite returns when pmids is missing or malformed.
FALLBACK_DUMP_MIN = 500
HTTP_OK = 200


def _data(response: RecordedResponse) -> list[dict]:
    try:
        body = response.json()
    except ValueError:
        return []
    if isinstance(body, dict) and isinstance(body.get("data"), list):
        return [item for item in body["data"] if isinstance(item, dict)]
    return []


def _count(response: RecordedResponse) -> int | None:
    return len(_data(response))


def _ids(response: RecordedResponse) -> list[str]:
    return [
        str(item["pmid"]) for item in _data(response) if item.get("pmid") is not None
    ]


def _native_error(response: RecordedResponse) -> str | None:
    """iCite carries no in-body error convention."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> ICiteClient:
    """Build an ICiteClient from the host credentials (none needed)."""
    return ICiteClient(
        ICiteSettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    """The client rejects non-PMID values locally with ConfigurationError."""
    async with _client(context.credentials) as client:
        pub = await client.pubs.get("abc")
    return ClientObservation(
        count=1,
        ids=[str(pub.pmid)] if pub.pmid is not None else [],
        note="pubs.get('abc'); raises ConfigurationError before sending",
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """The client maps the 200 empty data list of a missing PMID to NotFoundError."""
    async with _client(context.credentials) as client:
        pub = await client.pubs.get(MISSING_PMID)
    return ClientObservation(
        count=1,
        ids=[str(pub.pmid)] if pub.pmid is not None else [],
        note=f"pubs.get({MISSING_PMID!r})",
    )


async def _malformed_pmid_dump_raw(context: ProbeContext) -> Observation:
    """Malformed pmids=abc silently returns the first 1,000 publications."""
    outcome = await context.client.send(
        "icite.malformed-pmid-returns-dump.raw",
        Req(url=PUBS_URL, params={"pmids": "abc"}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    count = _count(outcome.response)
    if status_unobserved(status):
        return Observation(reproduced=None, details={"status": status})
    reproduced = status == HTTP_OK and count is not None and count >= FALLBACK_DUMP_MIN
    return Observation(
        reproduced=reproduced,
        details={"status": status, "count": count},
    )


async def _unknown_pmid_200_empty_raw(context: ProbeContext) -> Observation:
    """An unknown PMID answers HTTP 200 with an empty data list instead of 404."""
    outcome = await context.client.send(
        "icite.unknown-pmid-200-empty.raw",
        Req(url=f"{PUBS_URL}/{MISSING_PMID}"),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    count = _count(outcome.response)
    if status_unobserved(status):
        return Observation(reproduced=None, details={"status": status})
    return Observation(
        reproduced=status == HTTP_OK and count == 0,
        details={"status": status, "count": count},
    )


BATTERY = ApiBattery(
    api="icite",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    # Matches ICiteSettings default of 2 req/s.
    min_interval=0.5,
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(url=PUBS_URL, params={"pmids": "abc"}),
            baselines={"unfiltered": Req(url=PUBS_URL)},
            client_call=_p1_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Malformed non-integer PMID; upstream silently answers the "
            "first 1,000 publications, while the client guards locally with "
            "ConfigurationError.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=PUBS_URL, params={"pmid": KNOWN_PMID}),
            baselines={
                "unfiltered": Req(url=PUBS_URL),
                "filtered": Req(url=PUBS_URL, params={"pmids": KNOWN_PMID}),
            },
            notes="Misspelled pmids parameter key; upstream ignores unknown "
            "parameters and answers the 1,000-record dump.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=PUBS_URL),
            na_reason="The iCite /pubs route has no page-size parameter; "
            "parameterless requests always return a fixed 1,000-record window.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=PUBS_URL),
            na_reason="The iCite /pubs route has no paging, offset, or cursor "
            "parameters.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{PUBS_URL}/{MISSING_PMID}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Syntactically valid nonexistent PMID; upstream answers HTTP "
            "200 with {'data': []} and the client raises NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=f"{PUBS_URL}/{KNOWN_PMID}"),
            notes="Descriptive: quota headers on an ordinary 200 publication read.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="icite.malformed-pmid-returns-dump",
        api="icite",
        description="A malformed pmids value (pmids=abc) answers HTTP 200 with "
        "the first 1,000 publications instead of a 4xx error.",
        expected_upstream_defect=(
            "Callers passing an unvalidated identifier silently receive 1,000 "
            "unrelated publications instead of an error."
        ),
        raw=_malformed_pmid_dump_raw,
        client=_p1_client,
        expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
    ),
    TargetedProbe(
        probe_id="icite.unknown-pmid-200-empty",
        api="icite",
        description="A single-record lookup for an unknown PMID answers HTTP "
        "200 with {'data': []} instead of HTTP 404.",
        expected_upstream_defect=(
            "Absence is signalled silently with HTTP 200 and an empty list."
        ),
        raw=_unknown_pmid_200_empty_raw,
        client=_p5_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
]
