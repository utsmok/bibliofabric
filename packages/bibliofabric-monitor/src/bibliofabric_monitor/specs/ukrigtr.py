"""The UKRI Gateway to Research battery and targeted probes.

The GTR-2 API was retired by UKRI in December 2026 and answers 410 on
every route, so the battery and the probes target the GTR-3 service
(`https://gtr.ukri.org/api/v3`). GTR-3 answers errors with HTTP statuses
(404 for a missing award), so the convention is HTTP_STATUS and
``native_error`` always reports None. Envelope totals live under
``paging.totalSize`` and records under list keys whose entries wrap the
record in a ``*ListItem`` key. Every GTR-3 request needs the
``application/json`` Accept header, which the battery auth supplies and
the targeted requests set explicitly. The metadata is not CC0, so body
excerpts stay off.

A probe whose control request answers 410 reports ``Observation(retired=
True)``: the API itself is gone, so a defect verdict would be meaningless.
"""

from collections.abc import Mapping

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

GTR3_API = "https://gtr.ukri.org/api/v3"
V3_AWARDS = f"{GTR3_API}/awards"
V3_ORGANISATIONS = f"{GTR3_API}/organisations"

#: Headers every GTR-3 request needs.
GTR3_ACCEPT = "application/json"

#: HTTP status the battery treats as success.
HTTP_OK = 200
#: HTTP status for a loud missing record.
HTTP_NOT_FOUND = 404
#: HTTP status of a retired API.
HTTP_GONE = 410

#: A broad query (5460 live hits on 2026-12-18) used for the parameter probes.
GTR3_QUERY = "catalysis"

#: A syntactically valid uuid that is not registered (checked live 2026-12-18).
MISSING_AWARD_ID = "00000000-0000-0000-0000-000000000000"

#: A live organisation whose record carries a UKPRN external id.
KNOWN_ORGANISATION_ID = "43da475d-8278-4e22-a2e8-98510b81f402"
#: The UKPRN that record carries (read live 2026-12-18).
UKPRN_FROM_RECORD = "10007777"

#: The award list answers 100 records per page and reports 500 pages
#: (totalPages is capped at 500 by the upstream window).
V3_PAGE_SIZE = 100
V3_TOTAL_PAGES = 500


def _first_int(value: object) -> int | None:
    """Read an int from a plain int or a single-element list (GTR-3 totals)."""
    if isinstance(value, int):
        return value
    if isinstance(value, list) and value and isinstance(value[0], int):
        return value[0]
    return None


def _paging(body: object) -> dict | None:
    body_dict = body if isinstance(body, dict) else None
    paging = body_dict.get("paging") if body_dict else None
    return paging if isinstance(paging, dict) else None


def _retired(response: RecordedResponse | None) -> Observation | None:
    """A 410 on the control request means the API itself is gone."""
    if response is None or response.status_code != HTTP_GONE:
        return None
    return Observation(
        reproduced=None,
        details={"problem": "api_retired", "status": response.status_code},
        retired=True,
    )


def _top_lists(response: RecordedResponse) -> list:
    body = response.json()
    if not isinstance(body, dict):
        return []
    records: list = []
    for value in body.values():
        if isinstance(value, list):
            records.extend(item for item in value if isinstance(item, dict))
    return records


def _unwrap_list_item(record: dict) -> dict:
    """GTR-3 list entries wrap their record in a ``*ListItem`` key."""
    for value in record.values():
        if isinstance(value, dict):
            return value
    return record


def _count(response: RecordedResponse) -> int | None:
    total = (_paging(response.json()) or {}).get("totalSize")
    if isinstance(total, int):
        return total
    return len(_top_lists(response))


def _ids(response: RecordedResponse) -> list[str]:
    values: list[str] = []
    for wrapper in _top_lists(response):
        record = _unwrap_list_item(wrapper)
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
    return _first_int((_paging(response.json()) or {}).get("size"))


def _has_next_link(response: RecordedResponse) -> bool:
    paging = _paging(response.json()) or {}
    page = _first_int(paging.get("page"))
    total_pages = _first_int(paging.get("totalPages"))
    if page is None or total_pages is None:
        return False
    return page < total_pages


def _v3_auth(credentials: Mapping[str, str]) -> AuthResult:
    return AuthResult(params={}, headers={"Accept": GTR3_ACCEPT})


def _client(credentials: Mapping[str, str]) -> UkriGtrClient:
    return UkriGtrClient(UkriGtrSettings(_env_file=None))


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        award = await client.v3.awards.get(MISSING_AWARD_ID)
    return ClientObservation(
        count=1,
        ids=[award.id] if award.id else [],
        note=f"v3.awards.get({MISSING_AWARD_ID!r})",
    )


async def _unknown_param_raw(context: ProbeContext) -> Observation:
    """An unknown parameter and an unknown facet value silently change nothing."""
    plain = await context.client.send(
        "ukrigtr.unknown-param.raw-plain",
        Req(
            url=V3_AWARDS,
            params={"query": GTR3_QUERY, "size": "20", "page": "1"},
            headers={"Accept": GTR3_ACCEPT},
        ),
    )
    retired = _retired(plain.response)
    if retired is not None:
        return retired
    zzz = await context.client.send(
        "ukrigtr.unknown-param.raw-zzz",
        Req(
            url=V3_AWARDS,
            params={"query": GTR3_QUERY, "zzz": "1", "size": "20", "page": "1"},
            headers={"Accept": GTR3_ACCEPT},
        ),
    )
    match_all = await context.client.send(
        "ukrigtr.unknown-param.raw-match-all",
        Req(url=V3_AWARDS, params={"size": "20", "page": "1"}),
    )
    f_ok = await context.client.send(
        "ukrigtr.unknown-param.raw-f-ok",
        Req(
            url=V3_AWARDS,
            params={"funder": "BBSRC", "size": "20", "page": "1"},
            headers={"Accept": GTR3_ACCEPT},
        ),
    )
    f_bad = await context.client.send(
        "ukrigtr.unknown-param.raw-f-bad",
        Req(
            url=V3_AWARDS,
            params={"funder": "zzz.1", "size": "20", "page": "1"},
            headers={"Accept": GTR3_ACCEPT},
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
    return Observation(
        reproduced=(
            plain_r.status_code == HTTP_OK
            and zzz_r.status_code == HTTP_OK
            and f_bad_r.status_code == HTTP_OK
            and _count(zzz_r) == _count(plain_r)
            and _ids(zzz_r) == ids_plain
            and _count(f_bad_r) == 0
        ),
        details={
            "status_plain": plain_r.status_code,
            "total_plain": _count(plain_r),
            "total_zzz": _count(zzz_r),
            "ids_zzz_equal_plain": _ids(zzz_r) == ids_plain,
            "total_match_all": _count(match_all_r),
            "total_f_bad": _count(f_bad_r),
            "total_f_ok": _count(f_ok_r),
        },
    )


async def _unknown_param_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.v3.awards.search(
            query=GTR3_QUERY, page_size=20, params={"zzz": "1"}
        )
    return ClientObservation(
        count=page.total,
        ids=[record.id for record in page.results[:5] if record.id],
        note="v3.awards.search(query=catalysis, params={zzz: 1}); the client "
        "sends the unknown key through, and upstream ignores it",
    )


def _paging_total(response: RecordedResponse) -> int | None:
    """Read ``paging.totalSize`` from a GTR-3 list envelope."""
    total = (_paging(response.json()) or {}).get("totalSize")
    return total if isinstance(total, int) else None


async def _comma_facet_raw(context: ProbeContext) -> Observation:
    """GTR-3 does not OR the values of a comma-joined facet filter.

    The comma form is compared with the repeated-parameter form of the same
    two funders. The documented failure holds when the two totals differ:
    on 2026-12-18 the comma form answered no awards and the repeated form
    answered 66,665 (a single funder answers 21,358).
    """
    details: dict[str, object] = {}
    totals: list[int | None] = []
    control: RecordedResponse | None = None
    for label, url, params in (
        ("comma", V3_AWARDS, {"funder": "BBSRC,EPSRC", "size": "100", "page": "1"}),
        ("repeated", f"{V3_AWARDS}?funder=BBSRC&funder=EPSRC&size=100&page=1", {}),
    ):
        outcome = await context.client.send(
            f"ukrigtr.comma-facet.raw.{label}",
            Req(url=url, headers={"Accept": GTR3_ACCEPT}, params=params),
        )
        response = outcome.response
        if label == "comma":
            control = response
        status = response.status_code if response else None
        total = (
            _paging_total(response)
            if response is not None and status == HTTP_OK
            else None
        )
        details[f"{label}_status"] = status
        details[f"total_{label}"] = total
        totals.append(total)
    retired = _retired(control)
    if retired is not None:
        return retired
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
    """v3 page 501 of 500 answers 200 with a full window of records.

    Checked live on 2026-12-18 (on 2026-12-06 the same request answered an
    empty envelope, so the behavior flips between releases); a far larger
    page number answers an empty envelope with zeroed totals.
    """
    page1 = await context.client.send(
        "ukrigtr.past-end-pages.raw-p1",
        Req(
            url=V3_AWARDS,
            headers={"Accept": GTR3_ACCEPT},
            params={"size": str(V3_PAGE_SIZE), "page": "1"},
        ),
    )
    retired = _retired(page1.response)
    if retired is not None:
        return retired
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
        _first_int((_paging(body1) or {}).get("totalPages"))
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
    retired = _retired(record.response)
    if retired is not None:
        return retired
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
    auth=_v3_auth,
    min_interval=1.0,
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=V3_AWARDS,
                params={"funder": "zzz.1", "size": "20", "page": "1"},
            ),
            baselines={
                "unfiltered": Req(url=V3_AWARDS, params={"size": "20", "page": "1"}),
                "filtered": Req(
                    url=V3_AWARDS,
                    params={"funder": "BBSRC", "size": "20", "page": "1"},
                ),
            },
            notes="Unknown value for the funder facet on the awards list; "
            "live check 2026-12-18 answered 200 with totalSize 0, so the "
            "unknown value silently matches nothing.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=V3_AWARDS,
                params={"quary": GTR3_QUERY, "size": "20", "page": "1"},
            ),
            baselines={
                "unfiltered": Req(url=V3_AWARDS, params={"size": "20", "page": "1"}),
                "filtered": Req(
                    url=V3_AWARDS,
                    params={"query": GTR3_QUERY, "size": "20", "page": "1"},
                ),
            },
            notes="Typo of the query key on the catalysis query; live check "
            "2026-12-18 answered the full unfiltered list, so the misspelled "
            "key is ignored.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=V3_AWARDS,
                params={"query": GTR3_QUERY, "size": "500", "page": "1"},
            ),
            requested_size=500,
            documented_max=100,
            notes="Five times the documented 100-record page maximum on the "
            "catalysis query whose total (5460) exceeds the request; live "
            "check 2026-12-18 answered 400, so the clamp is loud.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=V3_AWARDS,
                params={"size": str(V3_PAGE_SIZE), "page": str(V3_TOTAL_PAGES + 1)},
            ),
            baselines={
                "first_page": Req(
                    url=V3_AWARDS,
                    params={"size": str(V3_PAGE_SIZE), "page": "1"},
                ),
                "last_in_window_page": Req(
                    url=V3_AWARDS,
                    params={"size": str(V3_PAGE_SIZE), "page": str(V3_TOTAL_PAGES)},
                ),
            },
            window=V3_TOTAL_PAGES,
            notes="One page past the reported totalPages (500) of the "
            "match-all list; live check 2026-12-18 answered a full window "
            "of new records, so the past-the-end page looks like more data.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{V3_AWARDS}/{MISSING_AWARD_ID}"),
            client_call=_p5_client,
            notes="Syntactically valid uuid that is not registered on the "
            "award route; live check 2026-12-18 answered 404 with the JSON "
            "error body, so the miss is loud.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=V3_AWARDS,
                params={"query": GTR3_QUERY, "size": "20", "page": "1"},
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
            "Unknown GTR-3 query parameters are ignored: zzz=1 answers the "
            "identical catalysis page, and the unknown facet value "
            "funder=zzz.1 silently answers an empty list."
        ),
        expected_upstream_defect=(
            "A typo'd parameter silently does nothing and the consumer stores "
            "the wrong page as the answer."
        ),
        raw=_unknown_param_raw,
        client=_unknown_param_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="ukrigtr.comma-facet",
        api="ukrigtr",
        item_ids=["ukrigtr-16"],
        description=(
            "GTR-3 facet values joined by a comma read as one literal instead "
            "of OR-ing them: funder=BBSRC,EPSRC answers no awards while the "
            "repeated parameters funder=BBSRC&funder=EPSRC answer the union "
            "(66,665 awards on 2026-12-18)."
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
