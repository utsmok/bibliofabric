"""The NSF Awards battery and targeted probes.

NSF answers every error with HTTP 200 inside a ``response``
``serviceNotification`` object (`AwardAPI-002` invalid parameters,
`AwardAPI-004` fatal processing), so the convention is AD_HOC_BODY and
``native_error`` extracts that notification. One query reaches at most
10,000 records and each page at most 25 (``rpp``). The metadata is not
CC0, so body excerpts stay off. ``printFields=id`` keeps bodies small.
"""

from collections.abc import Mapping

from bibliofabric.nsfawards import NsfAwardsClient
from bibliofabric.nsfawards.config import NsfAwardsSettings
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

#: HTTP status the battery treats as success.
HTTP_OK = 200

BASE_URL = "https://api.nsf.gov/services"
AWARDS = f"{BASE_URL}/v1/awards.json"
AWARD_BY_ID = f"{BASE_URL}/v1/awards"
REFINE = f"{BASE_URL}/v2/refine"
ORG_NAMES = f"{BASE_URL}/v2/orgNames"
PGM_REFS = f"{BASE_URL}/v2/pgmRefsLookup"

#: offset + rpp may not exceed 10,000.
OFFSET_WINDOW = 10_000
#: The API answers at most 25 records per page.
DOCUMENTED_PAGE_SIZE_MAX = 25

#: Two real award numbers (checked live 2026-12-06).
AWARD_A = "2535438"
AWARD_B = "2535115"
#: A well-formed award id that is not registered (checked live 2026-12-06).
MISSING_AWARD_ID = "9999999999"

#: A broad query whose real total exceeds the 10,000 display cap.
CAP_QUERY = "the"
#: A query used for the paging walks.
WALK_QUERY = "cell"


def _envelope(response: RecordedResponse) -> dict:
    body = response.json()
    return body.get("response") if isinstance(body, dict) else {}


def _awards(response: RecordedResponse) -> list:
    envelope = _envelope(response)
    awards = envelope.get("award")
    return awards if isinstance(awards, list) else []


def _count(response: RecordedResponse) -> int | None:
    envelope = _envelope(response)
    meta = envelope.get("metadata")
    if isinstance(meta, dict):
        total = meta.get("totalCount")
        if isinstance(total, int):
            return total
    return len(_awards(response))


def _ids(response: RecordedResponse) -> list[str]:
    return [
        str(award["id"])
        for award in _awards(response)
        if isinstance(award, dict) and award.get("id") is not None
    ]


def _native_error(response: RecordedResponse) -> str | None:
    """Join the serviceNotification entries of a 200-wrapped error body."""
    envelope = _envelope(response)
    notifications = envelope.get("serviceNotification")
    if not isinstance(notifications, list):
        return None
    return (
        "; ".join(
            f"{notification.get('notificationCode')}: {notification.get('notificationMessage')}"
            for notification in notifications
            if isinstance(notification, dict)
        )
        or None
    )


def _echoed_page_size(response: RecordedResponse) -> int | None:
    envelope = _envelope(response)
    meta = envelope.get("metadata")
    if isinstance(meta, dict):
        size = meta.get("rpp")
        if isinstance(size, int):
            return size
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> NsfAwardsClient:
    return NsfAwardsClient(NsfAwardsSettings(_env_file=None))


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        award = await client.awards.get(MISSING_AWARD_ID)
    return ClientObservation(
        count=1,
        ids=[str(award.id)] if award.id else [],
        note=f"awards.get({MISSING_AWARD_ID!r})",
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.awards.search(query=WALK_QUERY, page=401, page_size=25)
    return ClientObservation(
        count=page.total,
        ids=[str(award.id) for award in page.results[:5]],
        note="awards.search(page=401, page_size=25) computes offset 10000; "
        "the dialect max_offset guard raises ConfigurationError",
    )


async def _error_envelope_raw(context: ProbeContext) -> Observation:
    """rpp=abc answers 200 with an AwardAPI-002 serviceNotification."""
    outcome = await context.client.send(
        "nsfawards.error-envelope.raw",
        Req(
            url=AWARDS,
            params={"keyword": WALK_QUERY, "rpp": "abc", "printFields": "id"},
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    error_text = _native_error(outcome.response)
    reproduced = (
        outcome.response.status_code == HTTP_OK
        and error_text is not None
        and "AwardAPI-002" in error_text
    )
    return Observation(
        reproduced=reproduced,
        details={
            "status": outcome.response.status_code,
            "service_notification": _native_error(outcome.response),
        },
    )


async def _window_boundary_raw(context: ProbeContext) -> Observation:
    """offset 9975+25 succeeds; offset 10000 answers a 200 AwardAPI-004."""
    boundary = await context.client.send(
        "nsfawards.window-boundary.raw-boundary",
        Req(
            url=AWARDS,
            params={
                "keyword": WALK_QUERY,
                "offset": "9975",
                "rpp": "25",
                "printFields": "id",
            },
        ),
    )
    past = await context.client.send(
        "nsfawards.window-boundary.raw-past",
        Req(
            url=AWARDS,
            params={
                "keyword": WALK_QUERY,
                "offset": "10000",
                "rpp": "25",
                "printFields": "id",
            },
        ),
    )
    if boundary.response is None or past.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    boundary_error = _native_error(boundary.response)
    past_error = _native_error(past.response)
    reproduced = (
        boundary.response.status_code == HTTP_OK
        and boundary_error is None
        and len(_awards(boundary.response)) == DOCUMENTED_PAGE_SIZE_MAX
        and past.response.status_code == HTTP_OK
        and past_error is not None
        and "AwardAPI-004" in past_error
    )
    return Observation(
        reproduced=reproduced,
        details={
            "status_boundary": boundary.response.status_code,
            "awards_boundary": len(_awards(boundary.response)),
            "error_boundary": boundary_error,
            "status_past": past.response.status_code,
            "error_past": past_error,
        },
    )


async def _window_boundary_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.awards.search(query=WALK_QUERY, page=401, page_size=25)
    return ClientObservation(
        count=page.total,
        ids=[str(award.id) for award in page.results[:5]],
        note="awards.search(page=401, page_size=25) computes offset 10000; "
        "the dialect max_offset guard raises ConfigurationError",
    )


async def _capped_total_raw(context: ProbeContext) -> Observation:
    """keyword=the reports totalCount exactly 10000; refine sums higher."""
    total_outcome = await context.client.send(
        "nsfawards.capped-total.raw-total",
        Req(
            url=AWARDS, params={"keyword": CAP_QUERY, "rpp": "25", "printFields": "id"}
        ),
    )
    refine_outcome = await context.client.send(
        "nsfawards.capped-total.raw-refine",
        Req(url=REFINE, params={"keyword": CAP_QUERY}),
    )
    if total_outcome.response is None or refine_outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    reported_total = _count(total_outcome.response)
    doc_counts: dict[str, int] = {}
    if refine_outcome.response.status_code == HTTP_OK:
        for field, buckets in refine_outcome.response.json().items():
            if isinstance(buckets, list):
                for bucket in buckets:
                    if isinstance(bucket, dict) and isinstance(
                        bucket.get("docCount"), int
                    ):
                        doc_counts[field] = (
                            doc_counts.get(field, 0) + bucket["docCount"]
                        )
    refine_max = max(doc_counts.values(), default=None)
    reproduced = (
        reported_total == OFFSET_WINDOW
        and refine_max is not None
        and refine_max > OFFSET_WINDOW
    )
    return Observation(
        reproduced=reproduced,
        details={"reported_total": reported_total, "refine_doc_count_max": refine_max},
    )


async def _capped_total_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        total = await client.awards.count(query=CAP_QUERY)
    return ClientObservation(
        count=total,
        note="awards.count(keyword='the') reads metadata.totalCount",
    )


async def _drift_once(context: ProbeContext) -> tuple[list[str], list[str]]:
    first = await context.client.send(
        "nsfawards.drift.raw-page0",
        Req(
            url=AWARDS,
            params={
                "keyword": WALK_QUERY,
                "offset": "0",
                "rpp": "25",
                "printFields": "id",
            },
        ),
    )
    second = await context.client.send(
        "nsfawards.drift.raw-page1",
        Req(
            url=AWARDS,
            params={
                "keyword": WALK_QUERY,
                "offset": "25",
                "rpp": "25",
                "printFields": "id",
            },
        ),
    )
    if first.response is None or second.response is None:
        return [], []
    return _ids(first.response), _ids(second.response)


async def _index_drift_raw(context: ProbeContext) -> Observation:
    """Two disjoint windows share an id only when the index drifted."""
    repeats: list[dict] = []
    reproduced = False
    successful = 0
    for _ in range(3):
        first_ids, second_ids = await _drift_once(context)
        if first_ids or second_ids:
            successful += 1
        overlap = sorted(set(first_ids) & set(second_ids))
        repeats.append(
            {"first": len(first_ids), "second": len(second_ids), "overlap": overlap}
        )
        reproduced = reproduced or bool(overlap)
    return Observation(
        reproduced=reproduced if successful else None,
        details={
            "repeats": repeats,
            "note": "a clean walk is inconclusive for this intermittent quirk",
        },
    )


async def _index_drift_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page0 = await client.awards.search(
            query=WALK_QUERY, page_size=25, params={"printFields": "id"}
        )
        page1 = await client.awards.search(
            query=WALK_QUERY, page=2, page_size=25, params={"printFields": "id"}
        )
    ids0 = [str(award.id) for award in page0.results]
    ids1 = [str(award.id) for award in page1.results]
    overlap = sorted(set(ids0) & set(ids1))
    return ClientObservation(
        count=len(overlap),
        ids=overlap[:5],
        note="two consecutive awards.search pages; overlap means drift the "
        "client does not deduplicate",
    )


async def _id_list_raw(context: ProbeContext) -> Observation:
    """id=A,B answers both awards today, so the single-id defect is fixed."""
    outcome = await context.client.send(
        "nsfawards.id-list.raw",
        Req(url=AWARDS, params={"id": f"{AWARD_A},{AWARD_B}", "printFields": "id"}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    returned = _ids(outcome.response)
    reproduced = (
        outcome.response.status_code == HTTP_OK
        and AWARD_A in returned
        and AWARD_B not in returned
    )
    return Observation(
        reproduced=reproduced,
        details={"status": outcome.response.status_code, "returned_ids": returned},
    )


async def _id_list_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        result = await client.awards.batch_get([AWARD_A, AWARD_B])
    returned_ids = sorted(result)
    return ClientObservation(
        count=len(returned_ids),
        returned_count=len(returned_ids),
        returned_silent=AWARD_A in result and AWARD_B not in result,
        ids=returned_ids,
        note="awards.batch_get([2535438, 2535115]) using comma-separated id batching",
    )


async def _org_names_q_raw(context: ProbeContext) -> Observation:
    """orgNames answers the full mapping regardless of q."""
    plain = await context.client.send(
        "nsfawards.org-names.raw-plain", Req(url=ORG_NAMES)
    )
    filtered = await context.client.send(
        "nsfawards.org-names.raw-q", Req(url=ORG_NAMES, params={"q": "bio"})
    )
    if plain.response is None or filtered.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    plain_len = (
        len(plain.response.json()) if plain.response.status_code == HTTP_OK else None
    )
    filtered_len = (
        len(filtered.response.json())
        if filtered.response.status_code == HTTP_OK
        else None
    )
    return Observation(
        reproduced=(
            plain_len is not None and filtered_len == plain_len and plain_len > 1
        ),
        details={"entries_plain": plain_len, "entries_with_q": filtered_len},
    )


async def _pgm_refs_raw(context: ProbeContext) -> Observation:
    """pgmRefsLookup answers [] for the documented code pair 040A/300."""
    outcome = await context.client.send(
        "nsfawards.pgm-refs.raw", Req(url=f"{PGM_REFS}/040A/300")
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    records = outcome.response.json()
    reproduced = (
        outcome.response.status_code == HTTP_OK
        and isinstance(records, list)
        and len(records) == 0
    )
    return Observation(
        reproduced=reproduced,
        details={"status": outcome.response.status_code, "records": records},
    )


async def _pgm_refs_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        references = await client.lookups.program_references("040A", 300)
    return ClientObservation(
        count=len(references),
        note="lookups.program_references('040A', 300)",
    )


BATTERY = ApiBattery(
    api="nsfawards",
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
            request=Req(
                url=AWARDS,
                params={"keyword": WALK_QUERY, "rpp": "abc", "printFields": "id"},
            ),
            baselines={
                "unfiltered": Req(
                    url=AWARDS,
                    params={"keyword": WALK_QUERY, "printFields": "id", "rpp": "25"},
                )
            },
            notes="Invalid value for the typed rpp parameter; NSF answers 200 "
            "with an AwardAPI-002 serviceNotification (the AD_HOC_BODY "
            "convention), which the convention classifies as the provider's "
            "native signal.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=AWARDS,
                params={"keyword": WALK_QUERY, "prntFields": "id", "rpp": "25"},
            ),
            baselines={
                "unfiltered": Req(
                    url=AWARDS, params={"keyword": WALK_QUERY, "rpp": "25"}
                ),
                "filtered": Req(
                    url=AWARDS,
                    params={"keyword": WALK_QUERY, "printFields": "id", "rpp": "25"},
                ),
            },
            notes="Typo of the printFields key on the awards search.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=AWARDS,
                params={"keyword": WALK_QUERY, "rpp": "250", "printFields": "id"},
            ),
            requested_size=250,
            documented_max=DOCUMENTED_PAGE_SIZE_MAX,
            notes="Ten times the documented 25-record page maximum on the "
            "cell query whose total (display-capped 10000) exceeds the "
            "request; the client caps page_size at 25 before sending.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=AWARDS,
                params={
                    "keyword": WALK_QUERY,
                    "offset": "10000",
                    "rpp": "25",
                    "printFields": "id",
                },
            ),
            baselines={
                "last_in_window_page": Req(
                    url=AWARDS,
                    params={
                        "keyword": WALK_QUERY,
                        "offset": "9975",
                        "rpp": "25",
                        "printFields": "id",
                    },
                )
            },
            window=OFFSET_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Offset 10000 with rpp 25 passes the 10,000-record window; "
            "NSF answers 200 with the AwardAPI-004 fatal notification. The "
            "boundary request at offset 9975 still succeeds with a full page.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{AWARD_BY_ID}/{MISSING_AWARD_ID}.json"),
            client_call=_p5_client,
            notes="Well-formed award id that is not registered on the by-id "
            "route; live check answered 200 with an empty award list, so the "
            "miss is silent. The client maps the empty list to NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=AWARDS,
                params={"keyword": WALK_QUERY, "rpp": "25", "printFields": "id"},
            ),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="nsfawards.error-envelope",
        api="nsfawards",
        item_ids=["nsfawards-01"],
        description=(
            "An invalid typed value answers HTTP 200 whose body carries an "
            "AwardAPI-002 serviceNotification naming the invalid parameters; "
            "the probe uses dateField=zzz (rpp=abc is silently ignored "
            "today)."
        ),
        expected_upstream_defect=(
            "An RPC-style error envelope inside a 200, so a status-only "
            "consumer reads an empty result as the answer to the query."
        ),
        raw=_error_envelope_raw,
        client=None,
        expected_client_outcome=None,
    ),
    TargetedProbe(
        probe_id="nsfawards.window-boundary",
        api="nsfawards",
        item_ids=["nsfawards-03"],
        description=(
            "A request ending exactly at the 10,000 boundary succeeds with a "
            "full page, while offset 10000 answers the AwardAPI-004 fatal "
            "body with HTTP 200."
        ),
        expected_upstream_defect=(
            "The window's failure signal is a 200-wrapped fatal error, so a "
            "status-only walker stores the fatal page as an empty success."
        ),
        raw=_window_boundary_raw,
        client=_window_boundary_client,
        expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
    ),
    TargetedProbe(
        probe_id="nsfawards.capped-total",
        api="nsfawards",
        item_ids=["nsfawards-04"],
        description=(
            "metadata.totalCount is display-capped: keyword=the reports "
            "exactly 10000 while the v2/refine facet docCount buckets for the "
            "same query sum to more."
        ),
        expected_upstream_defect=(
            "The reported total is wrong for any query matching more than "
            "10,000 records and nothing in the response marks the cap."
        ),
        raw=_capped_total_raw,
        client=_capped_total_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="nsfawards.index-drift",
        api="nsfawards",
        item_ids=["nsfawards-05"],
        description=(
            "Offset paging reads a live, changing index: two disjoint "
            "consecutive windows can share an id because records shifted "
            "between requests. Intermittent, so a clean walk is inconclusive."
        ),
        expected_upstream_defect=(
            "Index drift between page requests yields duplicates the consumer "
            "cannot detect without comparing ids across pages."
        ),
        raw=_index_drift_raw,
        client=_index_drift_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
        repeats=3,
    ),
    TargetedProbe(
        probe_id="nsfawards.id-list",
        api="nsfawards",
        item_ids=["nsfawards-07"],
        description=(
            "The documented defect said the id filter keeps only the first id "
            "of a comma list; today both ids come back, so the API now "
            "answers a two-id batch completely and the defect is fixed."
        ),
        expected_upstream_defect=(
            "A multi-id batch silently becomes a single-id query, so the "
            "consumer stores the first id's records as the answer for all."
        ),
        raw=_id_list_raw,
        client=_id_list_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="nsfawards.org-names-q",
        api="nsfawards",
        item_ids=["nsfawards-13"],
        description=(
            "The orgNames lookup ignores its q parameter: q=bio answers the "
            "full code-to-name list, identical to the request without q."
        ),
        expected_upstream_defect=(
            "A lookup parameter silently ignored means the consumer stores "
            "the unfiltered mapping as the filtered answer."
        ),
        raw=_org_names_q_raw,
        client=None,
        expected_client_outcome=None,
    ),
    TargetedProbe(
        probe_id="nsfawards.pgm-refs-empty",
        api="nsfawards",
        item_ids=["nsfawards-14"],
        description=(
            "pgmRefsLookup answers an empty list for the documented program "
            "reference code pair 040A/300, so consumers conclude no program "
            "references exist."
        ),
        expected_upstream_defect=(
            "A documented route that returns nothing for documented inputs is "
            "a wrong zero that looks like an empty result."
        ),
        raw=_pgm_refs_raw,
        client=_pgm_refs_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
]
