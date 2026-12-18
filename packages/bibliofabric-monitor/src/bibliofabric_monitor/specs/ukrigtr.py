"""The UKRI Gateway to Research battery and targeted probes.

GTR-2 answers errors with HTTP statuses (404 for a missing project), so
the convention is HTTP_STATUS and ``native_error`` always reports None.
GTR-2 answers carry ``totalSize`` and ``totalPages`` at the top level and
records under list keys; GTR-3 wraps totals in a single-element list, so
the extractors tolerate both. Every GTR-2 request needs the
``application/vnd.rcuk.gtr.json-v7`` Accept header, which the battery
auth supplies; targeted GTR-3 requests set ``application/json`` and win
over the merged auth. The metadata is not CC0, so body excerpts stay off.
"""

from collections.abc import Mapping

from bibliofabric import ConfigurationError
from bibliofabric.ukrigtr import UkriGtrClient, V3AwardFilters
from bibliofabric.ukrigtr.config import UkriGtrSettings
from bibliofabric_monitor.classify import EQUAL_COUNT_TOLERANCE, ClientOutcome
from bibliofabric_monitor.spec import (
    ApiBattery,
    AuthResult,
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

GTR2_API = "https://gtr.ukri.org/gtr/api"
#: HTTP status the battery treats as success.
HTTP_OK = 200
#: HTTP status for a loud missing record.
HTTP_NOT_FOUND = 404

PROJECTS = f"{GTR2_API}/projects"
OUTCOMES = f"{GTR2_API}/outcomes"
FURTHER_FUNDINGS = f"{GTR2_API}/outcomes/furtherfundings"
GTR3_API = "https://gtr.ukri.org/api/v3"
V3_AWARDS = f"{GTR3_API}/awards"
V3_ORGANISATIONS = f"{GTR3_API}/organisations"

#: Headers every GTR-2 request needs.
GTR2_ACCEPT = "application/vnd.rcuk.gtr.json-v7"
GTR3_ACCEPT = "application/json"

#: A broad GTR-2 query (2459 live hits) used for the parameter probes.
GTR2_QUERY = "catalysis"

#: The first project uuid of the match-all list (live 2026-12-06).
KNOWN_PROJECT_ID = "13D8539D-2FF6-4FAC-A36C-005678E6DAFF"
#: A syntactically valid uuid that is not registered (checked live 2026-12-06).
MISSING_PROJECT_ID = "00000000-0000-0000-0000-000000000000"

#: A live organisation whose record carries a UKPRN external id.
KNOWN_ORGANISATION_ID = "43da475d-8278-4e22-a2e8-98510b81f402"
#: The UKPRN that record carries (read live 2026-12-06).
UKPRN_FROM_RECORD = "10007777"

#: GTR-2 pages the match-all list into 15871 pages (live 2026-12-06).
GTR2_TOTAL_PAGES = 15871

#: The v3 award list answers 100 records per page and reports 500 pages.
V3_PAGE_SIZE = 100


def _first_int(value: object) -> int | None:
    """Read an int from a plain int or a single-element list (GTR-3 totals)."""
    if isinstance(value, int):
        return value
    if isinstance(value, list) and value and isinstance(value[0], int):
        return value[0]
    return None


def _top_lists(response: RecordedResponse) -> list:
    body = response.json()
    if not isinstance(body, dict):
        return []
    if isinstance(body.get("record"), list):
        return body["record"]
    records: list = []
    for value in body.values():
        if isinstance(value, list):
            records.extend(item for item in value if isinstance(item, dict))
    return records


def _count(response: RecordedResponse) -> int | None:
    body = response.json()
    if not isinstance(body, dict):
        return None
    for key in ("totalSize", "totals"):
        if key in body:
            total = _first_int(body[key])
            if total is not None:
                return total
    return len(_top_lists(response))


def _ids(response: RecordedResponse) -> list[str]:
    values: list[str] = []
    for record in _top_lists(response):
        if isinstance(record, dict):
            record_id = record.get("id")
            if record_id is None:
                ext_id = record.get("extId")
                if isinstance(ext_id, dict):
                    record_id = ext_id.get("value")
            if record_id is not None:
                values.append(str(record_id))
    return values


def _native_error(response: RecordedResponse) -> str | None:
    """Errors arrive with HTTP statuses; there is no in-body error field."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    body = response.json()
    if isinstance(body, dict):
        return _first_int(body.get("pageSize")) or _first_int(body.get("size"))
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    body = response.json()
    if not isinstance(body, dict):
        return False
    page = _first_int(body.get("page"))
    total_pages = _first_int(body.get("totalPages"))
    if page is None or total_pages is None:
        return False
    return page < total_pages


def _gtr2_auth(credentials: Mapping[str, str]) -> AuthResult:
    return AuthResult(params={}, headers={"Accept": GTR2_ACCEPT})


def _client(credentials: Mapping[str, str]) -> UkriGtrClient:
    return UkriGtrClient(UkriGtrSettings(_env_file=None))


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        project = await client.projects.get(MISSING_PROJECT_ID)
    return ClientObservation(
        count=1,
        ids=[project.id] if project.id else [],
        note=f"projects.get({MISSING_PROJECT_ID!r})",
    )


async def _unknown_param_raw(context: ProbeContext) -> Observation:
    """zzz=1 and f=pro.x leave the answers identical to the clean query."""
    plain = await context.client.send(
        "ukrigtr.unknown-param.raw-plain",
        Req(
            url=PROJECTS,
            params={"q": GTR2_QUERY, "s": "10", "p": "1"},
            headers={"Accept": GTR2_ACCEPT},
        ),
    )
    zzz = await context.client.send(
        "ukrigtr.unknown-param.raw-zzz",
        Req(
            url=PROJECTS,
            params={"q": GTR2_QUERY, "zzz": "1", "s": "10", "p": "1"},
            headers={"Accept": GTR2_ACCEPT},
        ),
    )
    match_all = await context.client.send(
        "ukrigtr.unknown-param.raw-match-all",
        Req(
            url=PROJECTS, params={"s": "10", "p": "1"}, headers={"Accept": GTR2_ACCEPT}
        ),
    )
    f_ok = await context.client.send(
        "ukrigtr.unknown-param.raw-f-ok",
        Req(
            url=PROJECTS,
            params={"f": "pro.t", "s": "10", "p": "1"},
            headers={"Accept": GTR2_ACCEPT},
        ),
    )
    f_bad = await context.client.send(
        "ukrigtr.unknown-param.raw-f-bad",
        Req(
            url=PROJECTS,
            params={"f": "pro.x", "s": "10", "p": "1"},
            headers={"Accept": GTR2_ACCEPT},
        ),
    )
    plain_r = plain.response
    zzz_r = zzz.response
    match_all_r = match_all.response
    f_ok_r = f_ok.response
    f_bad_r = f_bad.response
    if (
        plain_r is None
        or zzz_r is None
        or match_all_r is None
        or f_ok_r is None
        or f_bad_r is None
    ):
        return Observation(reproduced=None, details={"problem": "transport_error"})
    ids_plain = _ids(plain_r)
    ids_match_all = _ids(match_all_r)
    return Observation(
        reproduced=(
            plain_r.status_code == HTTP_OK
            and zzz_r.status_code == HTTP_OK
            and f_bad_r.status_code == HTTP_OK
            and _count(zzz_r) == _count(plain_r)
            and _ids(zzz_r) == ids_plain
            and _count(f_bad_r) == _count(match_all_r)
        ),
        details={
            "status_plain": plain_r.status_code,
            "total_plain": _count(plain_r),
            "total_zzz": _count(zzz_r),
            "ids_zzz_equal_plain": _ids(zzz_r) == ids_plain,
            "total_match_all": _count(match_all_r),
            "total_f_bad": _count(f_bad_r),
            "ids_f_bad_equal_match_all": _ids(f_bad_r) == ids_match_all,
            "total_f_ok": _count(f_ok_r),
        },
    )


async def _unknown_param_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.projects.search(
            query=GTR2_QUERY, page_size=10, params={"zzz": "1"}
        )
    return ClientObservation(
        count=page.total,
        ids=[record.id for record in page.results[:5] if record.id],
        note="projects.search(q=catalysis, params={zzz: 1}); the client does "
        "not type the f restriction, so unknown keys pass through",
    )


async def _id_param_raw(context: ProbeContext) -> Observation:
    """id=<uuid> on /projects answers the full unfiltered list."""
    plain = await context.client.send(
        "ukrigtr.id-param.raw-plain",
        Req(
            url=PROJECTS, params={"s": "10", "p": "1"}, headers={"Accept": GTR2_ACCEPT}
        ),
    )
    filtered = await context.client.send(
        "ukrigtr.id-param.raw-id",
        Req(
            url=PROJECTS,
            params={"id": KNOWN_PROJECT_ID, "s": "10", "p": "1"},
            headers={"Accept": GTR2_ACCEPT},
        ),
    )
    plain_response = plain.response
    filtered_response = filtered.response
    if plain_response is None or filtered_response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    ids_plain = _ids(plain_response)
    return Observation(
        reproduced=(
            filtered_response.status_code == HTTP_OK
            and _count(filtered_response) == _count(plain_response)
            and _ids(filtered_response) == ids_plain
        ),
        details={
            "status_plain": plain_response.status_code,
            "total_plain": _count(plain_response),
            "total_with_id": _count(filtered_response),
            "ids_equal": _ids(filtered_response) == ids_plain,
        },
    )


async def _id_param_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        project = await client.projects.get(KNOWN_PROJECT_ID)
    return ClientObservation(
        count=1,
        ids=[project.id] if project.id else [],
        note=f"projects.get({KNOWN_PROJECT_ID!r}); the client uses the by-id route",
    )


async def _outcome_overlap_raw(context: ProbeContext) -> Observation:
    """Pages 1 and 2 of the merged outcome stream share most records."""
    page1 = await context.client.send(
        "ukrigtr.outcome-overlap.raw-p1",
        Req(
            url=OUTCOMES, params={"s": "10", "p": "1"}, headers={"Accept": GTR2_ACCEPT}
        ),
    )
    page2 = await context.client.send(
        "ukrigtr.outcome-overlap.raw-p2",
        Req(
            url=OUTCOMES, params={"s": "10", "p": "2"}, headers={"Accept": GTR2_ACCEPT}
        ),
    )
    if page1.response is None or page2.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    ids1 = set(_ids(page1.response))
    ids2 = set(_ids(page2.response))
    overlap = sorted(ids1 & ids2)
    reproduced = (
        page1.response.status_code == HTTP_OK
        and page2.response.status_code == HTTP_OK
        and bool(ids1)
        and len(overlap) >= len(ids1) / 2
    )
    return Observation(
        reproduced=reproduced,
        details={
            "ids_page1": len(ids1),
            "ids_page2": len(ids2),
            "overlap": overlap,
            "shared_fraction": len(overlap) / max(len(ids1), 1),
        },
    )


async def _outcome_overlap_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        try:
            iterator = client.outcomes.iterate(page_size=10)
            first = [record.id async for record in iterator]  # type: ignore[attr-defined]
            note = f"iterate yielded {len(first)} records without error"
        except ConfigurationError as error:
            first = []
            note = f"iterate raised ConfigurationError: {error}"
    return ClientObservation(count=len(first), note=note)


async def _typo_envelope_raw(context: ProbeContext) -> Observation:
    """/outcomes/furtherfundings spells its envelope key futherfunding."""
    outcome = await context.client.send(
        "ukrigtr.typo-envelope.raw",
        Req(
            url=FURTHER_FUNDINGS,
            params={"s": "10", "p": "1"},
            headers={"Accept": GTR2_ACCEPT},
        ),
    )
    if outcome.response is None or outcome.response.status_code != HTTP_OK:
        status = outcome.response.status_code if outcome.response else None
        return Observation(
            reproduced=None,
            details={"problem": "transport_or_status", "status": status},
        )
    body = outcome.response.json()
    return Observation(
        reproduced=(
            isinstance(body, dict)
            and "futherfunding" in body
            and "furtherFunding" not in body
        ),
        details={"keys": sorted(body.keys()) if isinstance(body, dict) else None},
    )


async def _typo_envelope_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.outcomes.further_fundings.search(page_size=10)
    return ClientObservation(
        count=page.total if page.total is not None else len(page.results),
        ids=[record.id for record in page.results[:5] if record.id],
        note="outcomes.further_fundings().search(); the client reads both "
        "envelope spellings",
    )


def _paging_total(response: RecordedResponse) -> int | None:
    """Read ``paging.totalSize`` from a GTR-3 list envelope."""
    body = response.json()
    paging = body.get("paging") if isinstance(body, dict) else None
    total = paging.get("totalSize") if isinstance(paging, dict) else None
    return total if isinstance(total, int) else None


async def _comma_facet_raw(context: ProbeContext) -> Observation:
    """GTR-3 does not OR the values of a comma-joined facet filter.

    The comma form is compared with the repeated-parameter form of the same
    two funders. The documented failure holds when the two totals differ:
    on 2026-12-06 the comma form answered none or 11 of 66,665 awards.
    """
    details: dict[str, object] = {}
    totals: list[int | None] = []
    for label, url, params in (
        ("comma", V3_AWARDS, {"funder": "BBSRC,EPSRC", "size": "100", "page": "1"}),
        ("repeated", f"{V3_AWARDS}?funder=BBSRC&funder=EPSRC&size=100&page=1", {}),
    ):
        outcome = await context.client.send(
            f"ukrigtr.comma-facet.raw.{label}",
            Req(url=url, headers={"Accept": GTR3_ACCEPT}, params=params),
        )
        response = outcome.response
        status = response.status_code if response else None
        total = (
            _paging_total(response)
            if response is not None and status == HTTP_OK
            else None
        )
        details[f"{label}_status"] = status
        details[f"total_{label}"] = total
        totals.append(total)
    comma, repeated = totals
    if comma is None or repeated is None:
        return Observation(
            reproduced=None, details={**details, "problem": "transport_or_status"}
        )
    if repeated == 0:
        return Observation(
            reproduced=None,
            details={**details, "problem": "repeated_form_matches_nothing"},
        )
    return Observation(
        reproduced=abs(comma - repeated) / repeated > EQUAL_COUNT_TOLERANCE,
        details=details,
    )


async def _comma_facet_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.v3.awards.search(
            filters=V3AwardFilters(funder=["BBSRC", "EPSRC"]), page_size=1
        )
    return ClientObservation(
        count=page.total,
        ids=[record.id for record in page.results[:5] if record.id],
        note="v3.awards.search(funder=[BBSRC, EPSRC]); the client sends "
        "repeated funder parameters, which match a large set",
    )


async def _past_end_pages_raw(context: ProbeContext) -> Observation:
    """v3 page 501 of 500 answers 200 with a full window of records."""
    page1 = await context.client.send(
        "ukrigtr.past-end-pages.raw-p1",
        Req(
            url=V3_AWARDS,
            headers={"Accept": GTR3_ACCEPT},
            params={"size": str(V3_PAGE_SIZE), "page": "1"},
        ),
    )
    page501 = await context.client.send(
        "ukrigtr.past-end-pages.raw-p501",
        Req(
            url=V3_AWARDS,
            headers={"Accept": GTR3_ACCEPT},
            params={"size": str(V3_PAGE_SIZE), "page": "501"},
        ),
    )
    if page1.response is None or page501.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    body1 = page1.response.json()
    total_pages = (
        _first_int(body1.get("paging", {}).get("totalPages"))
        if isinstance(body1, dict)
        else None
    )
    ids501 = _ids(page501.response)
    return Observation(
        reproduced=(
            page1.response.status_code == HTTP_OK
            and total_pages is not None
            and page501.response.status_code == HTTP_OK
            and len(ids501) == V3_PAGE_SIZE
        ),
        details={
            "total_pages": total_pages,
            "status_page1": page1.response.status_code,
            "status_page501": page501.response.status_code,
            "records_page501": len(ids501),
        },
    )


async def _past_end_pages_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.v3.awards.search(page=501, page_size=V3_PAGE_SIZE)
    return ClientObservation(
        count=page.total,
        ids=[record.id for record in page.results[:5] if record.id],
        note="v3.awards.search(page=501); the client walks the past-the-end "
        "page without complaint",
    )


async def _ukprn_lookup_raw(context: ProbeContext) -> Observation:
    """The ukprn read from an organisation record answers 404 on lookup."""
    record = await context.client.send(
        "ukrigtr.ukprn-lookup.raw-record",
        Req(
            url=f"{V3_ORGANISATIONS}/{KNOWN_ORGANISATION_ID}",
            headers={"Accept": GTR3_ACCEPT},
        ),
    )
    if record.response is None or record.response.status_code != HTTP_OK:
        status = record.response.status_code if record.response else None
        return Observation(
            reproduced=None,
            details={"problem": "transport_or_status", "status": status},
        )
    body = record.response.json()
    ext_id = (
        body.get("organisationListItem", {}).get("extId", {})
        if isinstance(body, dict)
        else {}
    )
    ukprn = ext_id.get("value")
    if not ukprn:
        return Observation(reproduced=None, details={"problem": "no_ukprn"})
    lookup = await context.client.send(
        "ukrigtr.ukprn-lookup.raw-lookup",
        Req(
            url=f"{V3_ORGANISATIONS}/ukprn/{ukprn}",
            headers={"Accept": GTR3_ACCEPT},
        ),
    )
    if lookup.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    return Observation(
        reproduced=(lookup.response.status_code == HTTP_NOT_FOUND),
        details={
            "ukprn": ukprn,
            "status_lookup": lookup.response.status_code,
            "note": "200 means the lookup now resolves and the defect is fixed",
        },
    )


async def _ukprn_lookup_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        organisation = await client.v3.organisations.get(
            UKPRN_FROM_RECORD, idtype="ukprn"
        )
    return ClientObservation(
        count=1,
        ids=[organisation.id] if organisation.id else [],
        note=f"v3.organisations.get({UKPRN_FROM_RECORD!r}, idtype='ukprn')",
    )


BATTERY = ApiBattery(
    api="ukrigtr",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=_gtr2_auth,
    min_interval=1.0,
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=PROJECTS,
                params={"f": "zzz.1", "s": "10", "p": "1"},
                headers={"Accept": GTR2_ACCEPT},
            ),
            baselines={
                "unfiltered": Req(
                    url=PROJECTS,
                    params={"s": "10", "p": "1"},
                    headers={"Accept": GTR2_ACCEPT},
                ),
                "filtered": Req(
                    url=PROJECTS,
                    params={"f": "pro.t", "s": "10", "p": "1"},
                    headers={"Accept": GTR2_ACCEPT},
                ),
            },
            notes="Invalid value for the typed f (filter entity code) "
            "parameter; the documented vocabulary is pro.t, pub.o and "
            "friends, and the unknown value should be rejected.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=PROJECTS,
                params={"qq": GTR2_QUERY, "s": "10", "p": "1"},
                headers={"Accept": GTR2_ACCEPT},
            ),
            baselines={
                "unfiltered": Req(
                    url=PROJECTS,
                    params={"s": "10", "p": "1"},
                    headers={"Accept": GTR2_ACCEPT},
                ),
                "filtered": Req(
                    url=PROJECTS, params={"q": GTR2_QUERY, "s": "10", "p": "1"}
                ),
            },
            notes="Typo of the q key on the catalysis query; the misspelled "
            "key should be rejected or ignored as an unfiltered query.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=PROJECTS,
                params={"q": GTR2_QUERY, "s": "500", "p": "1"},
                headers={"Accept": GTR2_ACCEPT},
            ),
            requested_size=500,
            documented_max=V3_PAGE_SIZE,
            notes="Five times the documented 100-record page maximum on the "
            "catalysis query whose total (2459) exceeds the request.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=PROJECTS,
                params={"s": "10", "p": str(GTR2_TOTAL_PAGES + 1)},
                headers={"Accept": GTR2_ACCEPT},
            ),
            baselines={
                "first_page": Req(
                    url=PROJECTS,
                    params={"s": "10", "p": "1"},
                    headers={"Accept": GTR2_ACCEPT},
                ),
                "last_in_window_page": Req(
                    url=PROJECTS, params={"s": "10", "p": str(GTR2_TOTAL_PAGES)}
                ),
            },
            window=None,
            notes="One page past the reported totalPages (15871) of the "
            "match-all list; the answer shows whether GTR-2 past-the-end "
            "requests error, echo an empty page, or repeat records.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{PROJECTS}/{MISSING_PROJECT_ID}"),
            client_call=_p5_client,
            notes="Syntactically valid uuid that is not registered on the "
            "project route; live check answered 404, so the miss is loud.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=PROJECTS,
                params={"q": GTR2_QUERY, "s": "10", "p": "1"},
                headers={"Accept": GTR2_ACCEPT},
            ),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="ukrigtr.unknown-param",
        api="ukrigtr",
        item_ids=["ukrigtr-05"],
        description=(
            "Unknown GTR-2 query parameters are ignored: zzz=1 answers the "
            "identical catalysis page and the misspelled f code pro.x answers "
            "the unfiltered list instead of an error."
        ),
        expected_upstream_defect=(
            "A typo'd parameter silently does nothing and the consumer stores "
            "the unfiltered page as the answer."
        ),
        raw=_unknown_param_raw,
        client=_unknown_param_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="ukrigtr.id-param",
        api="ukrigtr",
        item_ids=["ukrigtr-06"],
        description=(
            "The GTR-2 id query parameter is ignored: id=<uuid> on /projects "
            "returns the full unfiltered project list."
        ),
        expected_upstream_defect=(
            "A batch lookup by id answers thousands of unrelated records; "
            "validating returned ids against the request is the only "
            "detection."
        ),
        raw=_id_param_raw,
        client=_id_param_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="ukrigtr.outcome-overlap",
        api="ukrigtr",
        item_ids=["ukrigtr-08"],
        description=(
            "The merged GTR-2 /outcomes route pages a global stream grouped "
            "by outcome type, and neighboring pages repeat most records: the "
            "page 1 and page 2 pair shared 9 of 10 ids."
        ),
        expected_upstream_defect=(
            "Walking the merged stream yields mostly duplicated pages, so "
            "counts and dedup assumptions are wrong."
        ),
        raw=_outcome_overlap_raw,
        client=_outcome_overlap_client,
        expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
    ),
    TargetedProbe(
        probe_id="ukrigtr.typo-envelope",
        api="ukrigtr",
        item_ids=["ukrigtr-09"],
        description=(
            "The per-type route /outcomes/furtherfundings spells its envelope "
            "key futherfunding (one r) while the merged stream spells the "
            "same key furtherFunding."
        ),
        expected_upstream_defect=(
            "A consumer reading the documented spelling on the per-type route "
            "finds no data and concludes none exists."
        ),
        raw=_typo_envelope_raw,
        client=_typo_envelope_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="ukrigtr.comma-facet",
        api="ukrigtr",
        item_ids=["ukrigtr-16"],
        description=(
            "GTR-3 facet values joined by a comma read as one literal instead "
            "of OR-ing them: funder=BBSRC,EPSRC answers none or a handful of "
            "awards while the repeated parameters funder=BBSRC&funder=EPSRC "
            "answer the union."
        ),
        expected_upstream_defect=(
            "The natural comma form of an OR filter silently answers a much "
            "smaller set, often none, and the consumer records wrong counts."
        ),
        raw=_comma_facet_raw,
        client=_comma_facet_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="ukrigtr.past-end-pages",
        api="ukrigtr",
        item_ids=["ukrigtr-17"],
        description=(
            "GTR-3 pages past totalPages answer 200 with full windows of "
            "records (page 501 of 500 carries 100 awards), so only page "
            "walking with no end signal bounds a collection walk."
        ),
        expected_upstream_defect=(
            "A past-the-end page looks like more data, so a walker without "
            "the totalPages comparison never terminates or silently "
            "duplicates records."
        ),
        raw=_past_end_pages_raw,
        client=_past_end_pages_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="ukrigtr.ukprn-lookup",
        api="ukrigtr",
        item_ids=["ukrigtr-19"],
        description=(
            "GTR-3 organisation lookups by idtype=ukprn answer 404 for a "
            "UKPRN read seconds earlier from the same organisation's record."
        ),
        expected_upstream_defect=(
            "The lookup denies an identifier that the record itself carries, "
            "so consumers conclude the linkage does not exist."
        ),
        raw=_ukprn_lookup_raw,
        client=_ukprn_lookup_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
]
