"""The ROR conformance battery and targeted probes.

ROR rejects a request with HTTP 200 and a body such as
``{"errors": ["..."]}`` for an unknown filter key, a page above 500,
malformed ``query.advanced`` syntax, and a request that carries both
``query`` and ``query.advanced``; an unknown query parameter answers
400. That 200-with-errors shape is the provider's own signal and not a
protocol, so the convention is AD_HOC_BODY and ``native_error`` reports
the first error string. List answers carry ``items``,
``number_of_results``, and a ``meta`` block of facets; pages hold
exactly 20 records with no page-size parameter and no cursor, so there
is no next link to report. ROR data is CC0.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.ror import OrganizationFilters, RorClient
from bibliofabric.ror.config import RorSettings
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

BASE_URL = "https://api.ror.org/v2/organizations"
ZENODO_RECORDS = "https://zenodo.org/api/records"

#: ROR pages hold exactly 20 records on pages 1 to 500.
DOCUMENTED_WINDOW = 10_000

#: The ISNI of University of Twente, the record the ISNI probes target.
ISNI_TWENTE = "0000 0004 0399 8953"
#: The Wikidata id of Universite Grenoble Alpes, spelled upper and lower case.
WIKIDATA_UPPER = "Q1547084"

#: Two ROR organization types for the pipe-character filter probe.
TYPE_EDUCATION = "education"
TYPE_HEALTHCARE = "healthcare"

HTTP_OK = 200
#: ROR serves 20 records per page.
ROR_PAGE_SIZE = 20


def _client(credentials: Mapping[str, str]) -> RorClient:
    """Build a RorClient; the API needs no credentials."""
    del credentials
    return RorClient(RorSettings(_env_file=None))


def _body(response: RecordedResponse) -> dict[str, Any]:
    body = response.json()
    return body if isinstance(body, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    value = _body(response).get("number_of_results")
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    items = _body(response).get("items", [])
    return [
        str(item.get("id"))
        for item in items
        if isinstance(item, dict) and item.get("id")
    ]


def _native_error(response: RecordedResponse) -> str | None:
    errors = _body(response).get("errors")
    if isinstance(errors, list) and errors:
        return str(errors[0])
    return None


def _echoed_page_size(response: RecordedResponse) -> None:
    """ROR echoes no page size; pages hold 20 records."""
    return


def _has_next_link(response: RecordedResponse) -> bool:
    """ROR pages by page number; the envelope carries no cursor or next link."""
    return False


async def _page_observation(note: str, page: Any) -> ClientObservation:
    return ClientObservation(
        count=page.total,
        ids=[str(record.id) for record in page.results[:10]],
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.organizations.search(
            params={"filter": "types:boguszz", "page": 1}
        )
    return await _page_observation(
        "organizations.search(params={'filter': 'types:boguszz'})", page
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.organizations.search(
            params={"filter": "typs:education", "page": 1}
        )
    return await _page_observation(
        "organizations.search(params={'filter': 'typs:education'})", page
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.organizations.search(
            OrganizationFilters(types=TYPE_EDUCATION), page=501, page_size=20
        )
    return await _page_observation(
        "organizations.search(OrganizationFilters(types='education'), page=501)", page
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.organizations.get("02zzzzzzz")
    return ClientObservation(
        count=1, ids=[str(record.id)], note="organizations.get('02zzzzzzz')"
    )


BATTERY = ApiBattery(
    api="ror",
    error_convention=ErrorConvention.AD_HOC_BODY,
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
            request=Req(url=BASE_URL, params={"filter": "types:boguszz", "page": "1"}),
            baselines={"unfiltered": Req(url=BASE_URL, params={"page": "1"})},
            client_call=_p1_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
            notes="Invalid value for a typed filter (types is an enum); ROR "
            "answers rejected filters with 200 and an errors array. The "
            "client sends the clause through raw params unchanged.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=BASE_URL, params={"filter": "typs:education", "page": "1"}),
            baselines={
                "unfiltered": Req(url=BASE_URL, params={"page": "1"}),
                "filtered": Req(
                    url=BASE_URL,
                    params={"filter": f"types:{TYPE_EDUCATION}", "page": "1"},
                ),
            },
            client_call=_p2_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Typo of a real filter key inside the filter parameter; "
            "bibliofabric.ror raises ConfigurationError on an errors envelope.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=BASE_URL, params={"page": "1"}),
            na_reason="no page-size parameter; pages hold exactly 20 records, so "
            "there is no page size to oversize",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=BASE_URL,
                params={"filter": f"types:{TYPE_EDUCATION}", "page": "501"},
            ),
            baselines={
                "first_page": Req(
                    url=BASE_URL,
                    params={"filter": f"types:{TYPE_EDUCATION}", "page": "1"},
                ),
                "last_in_window_page": Req(
                    url=BASE_URL,
                    params={"filter": f"types:{TYPE_EDUCATION}", "page": "500"},
                ),
            },
            window=DOCUMENTED_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Page 501 lies outside the served range 1 to 500; ROR answers "
            "200 with an errors array.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{BASE_URL}/02zzzzzzz"),
            client_call=_p5_client,
            notes="Syntactically valid, unregistered ROR id; the live route "
            "answers 404 with an errors array.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=BASE_URL, params={"query": "twente", "page": "1"}),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)


async def _send(context: ProbeContext, ref: str, req: Req) -> RecordedResponse:
    outcome = await context.client.send(ref, req)
    if outcome.response is None:
        raise RuntimeError("transport_error")
    return outcome.response


def _has_errors(response: RecordedResponse) -> bool:
    errors = _body(response).get("errors")
    return isinstance(errors, list) and bool(errors)


async def _errors_envelope_raw(context: ProbeContext) -> Observation:
    """Bare probe of filter=bogus:1 answering 200 with an errors array."""
    response = await _send(
        context,
        "ror.errors-envelope.raw",
        Req(url=BASE_URL, params={"filter": "bogus:1", "page": "1"}),
    )
    reproduced = None
    if response.status_code == HTTP_OK:
        reproduced = _has_errors(response)
    return Observation(
        reproduced=reproduced,
        details={"status": response.status_code, "errors": _native_error(response)},
    )


async def _errors_envelope_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.organizations.search(
            params={"filter": "bogus:1", "page": 1}
        )
    return await _page_observation(
        "organizations.search(params={'filter': 'bogus:1'})", page
    )


async def _page_cap_raw(context: ProbeContext) -> Observation:
    """Bare probe of page=501 answering an errors envelope and page=500 records."""
    past = await _send(
        context,
        "ror.page-cap.raw.past",
        Req(url=BASE_URL, params={"page": "501"}),
    )
    last = await _send(
        context,
        "ror.page-cap.raw.last",
        Req(url=BASE_URL, params={"page": "500"}),
    )
    reproduced = None
    if past.status_code == HTTP_OK and last.status_code == HTTP_OK:
        reproduced = bool(_has_errors(past) and len(_ids(last)) == ROR_PAGE_SIZE)
    return Observation(
        reproduced=reproduced,
        details={
            "past_status": past.status_code,
            "past_errors": _native_error(past),
            "last_status": last.status_code,
            "last_ids": len(_ids(last)),
        },
    )


async def _page_cap_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.organizations.search(page=501, page_size=20)
    return await _page_observation("organizations.search(page=501)", page)


async def _paged_repeat_raw(context: ProbeContext) -> Observation:
    """Bare probe of a paged query repeating or skipping records between pages."""
    records: list[dict[str, Any]] = []
    total: int | None = None
    for page_number in (1, 2, 3):
        req = Req(
            url=BASE_URL,
            params={"query": "university of twente", "page": str(page_number)},
        )
        response = await _send(context, f"ror.paged-repeat.raw.p{page_number}", req)
        if response.status_code != HTTP_OK or _has_errors(response):
            return Observation(
                reproduced=None,
                details={
                    "status": response.status_code,
                    "page": page_number,
                    "errors": _native_error(response),
                },
            )
        if total is None:
            total = _count(response)
        records.extend(
            record
            for record in _body(response).get("items", [])
            if isinstance(record, dict)
        )
    distinct = {str(record.get("id")) for record in records if record.get("id")}
    if total is None:
        return Observation(reproduced=None, details={"problem": "no_total"})
    expected = min(60, total)
    duplicated = len(distinct) < len(records)
    skipped = len(records) < expected
    if expected == 0:
        return Observation(
            reproduced=None, details={"total": total, "problem": "no_hits"}
        )
    return Observation(
        reproduced=bool(duplicated or skipped),
        details={
            "total": total,
            "expected_records": expected,
            "collected_records": len(records),
            "distinct_ids": len(distinct),
        },
    )


async def _isni_keyword_raw(context: ProbeContext) -> Observation:
    """Bare probe of the keyword search missing an ISNI that query.advanced finds."""
    keyword = await _send(
        context,
        "ror.isni-keyword.raw.keyword",
        Req(url=BASE_URL, params={"query": ISNI_TWENTE.replace(" ", "")}),
    )
    advanced = await _send(
        context,
        "ror.isni-keyword.raw.advanced",
        Req(
            url=BASE_URL,
            params={"query.advanced": f'external_ids.all:"{ISNI_TWENTE}"'},
        ),
    )
    keyword_count = _count(keyword)
    advanced_count = _count(advanced)
    reproduced = None
    if (
        keyword.status_code == HTTP_OK
        and advanced.status_code == HTTP_OK
        and not _has_errors(advanced)
    ):
        reproduced = bool(keyword_count == 0 and advanced_count and advanced_count > 0)
    return Observation(
        reproduced=reproduced,
        details={"keyword_total": keyword_count, "advanced_total": advanced_count},
    )


async def _isni_exact_case_raw(context: ProbeContext) -> Observation:
    """Bare probe of external_ids.all being exact and case-sensitive."""
    upper = await _send(
        context,
        "ror.isni-exact-case.raw.upper",
        Req(
            url=BASE_URL,
            params={"query.advanced": f'external_ids.all:"{WIKIDATA_UPPER}"'},
        ),
    )
    lower = await _send(
        context,
        "ror.isni-exact-case.raw.lower",
        Req(
            url=BASE_URL,
            params={"query.advanced": f'external_ids.all:"{WIKIDATA_UPPER.lower()}"'},
        ),
    )
    upper_count = _count(upper)
    lower_count = _count(lower)
    reproduced = None
    if (
        upper.status_code == HTTP_OK
        and lower.status_code == HTTP_OK
        and not _has_errors(upper)
        and not _has_errors(lower)
    ):
        reproduced = bool(upper_count and upper_count > 0 and lower_count == 0)
    return Observation(
        reproduced=reproduced,
        details={"upper_total": upper_count, "lower_total": lower_count},
    )


async def _id_type_clause_raw(context: ProbeContext) -> Observation:
    """Bare probe of external_ids.type:isni ignoring the value next to it."""
    response = await _send(
        context,
        "ror.id-type-clause.raw",
        Req(
            url=BASE_URL,
            params={"query.advanced": f'external_ids.type:isni:"{ISNI_TWENTE}"'},
        ),
    )
    if response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={"status": response.status_code, "errors": _native_error(response)},
        )
    if _has_errors(response):
        # The documented defect: the parser misreads the type:value clause
        # and rejects the whole filter with an errors array.
        return Observation(
            reproduced=True,
            details={"status": response.status_code, "errors": _native_error(response)},
        )
    wanted = ISNI_TWENTE.replace(" ", "")
    has_stranger = False
    for record in _body(response).get("items", []):
        if not isinstance(record, dict):
            continue
        isnis: set[str] = set()
        for entry in record.get("external_ids", []) or []:
            if isinstance(entry, dict) and entry.get("type") == "isni":
                isnis.update(
                    str(value).replace(" ", "") for value in entry.get("all", []) or []
                )
        if isnis and wanted not in isnis:
            has_stranger = True
            break
    return Observation(
        reproduced=has_stranger,
        details={"requested_isni": wanted, "records": len(_ids(response))},
    )


async def _parser_colon_raw(context: ProbeContext) -> Observation:
    """Bare probe of a query value containing a colon failing the parser."""
    response = await _send(
        context,
        "ror.parser-colon.raw",
        Req(
            url=BASE_URL,
            params={
                "query.advanced": 'names.value:"https://grid.ac/institutes/grid.52788.30"'
            },
        ),
    )
    reproduced = None
    if response.status_code == HTTP_OK:
        reproduced = _has_errors(response)
    return Observation(
        reproduced=reproduced,
        details={"status": response.status_code, "errors": _native_error(response)},
    )


async def _parser_colon_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.organizations.search(
            advanced='names.value:"https://grid.ac/institutes/grid.52788.30"'
        )
    return await _page_observation(
        "organizations.search(advanced='names.value:\"https://grid.ac/...\")'", page
    )


async def _pipe_filter_raw(context: ProbeContext) -> Observation:
    """Bare probe of the pipe character in filter not meaning OR."""
    pipe = await _send(
        context,
        "ror.pipe-filter.raw.pipe",
        Req(
            url=(
                f"{BASE_URL}?filter=types:{TYPE_EDUCATION}%7Ctypes:{TYPE_HEALTHCARE}"
                "&page=1"
            ),
        ),
    )
    union = await _send(
        context,
        "ror.pipe-filter.raw.repeated",
        Req(
            url=(
                f"{BASE_URL}?filter=types:{TYPE_EDUCATION}"
                f"&filter=types:{TYPE_HEALTHCARE}&page=1"
            ),
        ),
    )
    pipe_ids = set(_ids(pipe))
    union_ids = set(_ids(union))
    if union.status_code != HTTP_OK or _has_errors(union) or not union_ids:
        return Observation(
            reproduced=None,
            details={
                "pipe_status": pipe.status_code,
                "union_status": union.status_code,
                "union_errors": _native_error(union),
            },
        )
    reproduced = pipe_ids != union_ids
    return Observation(
        reproduced=reproduced,
        details={
            "pipe_status": pipe.status_code,
            "pipe_ids": len(pipe_ids),
            "union_ids": len(union_ids),
            "pipe_errors": _native_error(pipe),
        },
    )


async def _zenodo_all_versions_raw(context: ProbeContext) -> Observation:
    """Bare probe of the Zenodo search collapsing the ror-data release series."""
    plain = await _send(
        context,
        "ror.zenodo-all-versions.raw.plain",
        Req(
            url=ZENODO_RECORDS, params={"q": "communities:ror-data", "type": "dataset"}
        ),
    )
    every = await _send(
        context,
        "ror.zenodo-all-versions.raw.all",
        Req(
            url=ZENODO_RECORDS,
            params={
                "q": "communities:ror-data",
                "type": "dataset",
                "all_versions": "true",
            },
        ),
    )

    def _total(response: RecordedResponse) -> int | None:
        hits = _body(response).get("hits", {})
        value = hits.get("total")
        if isinstance(value, int):
            return value
        if isinstance(value, dict):
            inner = value.get("value")
            return inner if isinstance(inner, int) else None
        return None

    plain_total = _total(plain)
    every_total = _total(every)
    reproduced = None
    if plain.status_code == HTTP_OK and every.status_code == HTTP_OK:
        reproduced = bool(
            every_total and plain_total is not None and every_total > plain_total
        )
    return Observation(
        reproduced=reproduced,
        details={"plain_total": plain_total, "all_versions_total": every_total},
    )


async def _zenodo_all_versions_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        releases = await client.dumps.releases(limit=3)
    return ClientObservation(
        count=len(releases),
        ids=[str(dump.record_id) for dump in releases[:3]],
        note="dumps.releases(limit=3) sends all_versions=true",
    )


TARGETED = [
    TargetedProbe(
        probe_id="ror.errors-envelope",
        api="ror",
        item_ids=["ror-01"],
        description=(
            "Unknown filter keys, pages above 500, malformed query.advanced, "
            "and query plus query.advanced answer 200 with an errors array."
        ),
        expected_upstream_defect=(
            "filter=bogus:1 answers HTTP 200 with an errors array, so a "
            "status-only client reports an empty result."
        ),
        raw=_errors_envelope_raw,
        client=_errors_envelope_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
    TargetedProbe(
        probe_id="ror.page-cap",
        api="ror",
        item_ids=["ror-03"],
        description=(
            "Pages hold exactly 20 records and only pages 1 to 500 are "
            "served, so one query reaches at most 10,000 records."
        ),
        expected_upstream_defect=(
            "page=501 answers 200 with an errors envelope while page=500 "
            "still returns 20 records."
        ),
        raw=_page_cap_raw,
        client=_page_cap_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
    TargetedProbe(
        probe_id="ror.paged-repeat",
        api="ror",
        item_ids=["ror-04"],
        description=(
            "A paged query without a filter can repeat or skip records "
            "between pages; one iteration returned 52 distinct records "
            "across 60 hits."
        ),
        expected_upstream_defect=(
            "Three pages of query=university of twente carry fewer than 60 "
            "distinct ids on affected runs."
        ),
        raw=_paged_repeat_raw,
        repeats=3,
    ),
    TargetedProbe(
        probe_id="ror.isni-keyword-miss",
        api="ror",
        item_ids=["ror-05"],
        description=(
            "The keyword query parameter does not find ISNIs in either "
            "spacing; the advanced external_ids.all lookup finds the record."
        ),
        expected_upstream_defect=(
            "query=0000000403998953 returns zero records while "
            "query.advanced=external_ids.all finds University of Twente."
        ),
        raw=_isni_keyword_raw,
    ),
    TargetedProbe(
        probe_id="ror.isni-exact-case",
        api="ror",
        item_ids=["ror-06"],
        description=(
            "query.advanced matching on external_ids.all is exact and "
            "case-sensitive: uppercase finds the record, lowercase finds "
            "nothing."
        ),
        expected_upstream_defect=(
            "external_ids.all:Q1547084 returns records and "
            "external_ids.all:q1547084 returns zero."
        ),
        raw=_isni_exact_case_raw,
    ),
    TargetedProbe(
        probe_id="ror.id-type-clause-value",
        api="ror",
        item_ids=["ror-07"],
        description=(
            "The clause external_ids.type:isni matches any record that has "
            "an ISNI, not the record whose value sits next to the clause."
        ),
        expected_upstream_defect=(
            "The answer carries a record whose ISNI differs from the value "
            "in the clause."
        ),
        raw=_id_type_clause_raw,
    ),
    TargetedProbe(
        probe_id="ror.parser-colon",
        api="ror",
        item_ids=["ror-09"],
        description=(
            "The query parser cannot search values containing a double "
            "quote, backslash, or colon, so a GRID URL query fails."
        ),
        expected_upstream_defect=(
            "A names.value query on a GRID URL answers 200 with an errors envelope."
        ),
        raw=_parser_colon_raw,
        client=_parser_colon_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
    TargetedProbe(
        probe_id="ror.pipe-filter",
        api="ror",
        item_ids=["ror-10"],
        description=(
            "The pipe character in the filter parameter does not mean OR; "
            "repeated keys mean OR and commas between keys mean AND."
        ),
        expected_upstream_defect=(
            "The result set of the pipe form differs from the union the "
            "repeated-key form returns."
        ),
        raw=_pipe_filter_raw,
    ),
    TargetedProbe(
        probe_id="ror.zenodo-all-versions",
        api="ror",
        item_ids=["ror-12"],
        description=(
            "Zenodo search without all_versions=true collapses the ror-data "
            "release series to its newest version, answering 3 records "
            "instead of 99."
        ),
        expected_upstream_defect=(
            "The plain search total is far below the all_versions=true "
            "total, so a dump walker misses every older release."
        ),
        raw=_zenodo_all_versions_raw,
        client=_zenodo_all_versions_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
]
