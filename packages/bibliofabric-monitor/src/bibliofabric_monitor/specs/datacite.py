"""The DataCite conformance battery and targeted probes.

DataCite signals errors with HTTP statuses (400 for bad parameters, 404
for unknown records), so the convention is HTTP_STATUS and
``native_error`` always reports None. List answers are JSON:API
envelopes: totals sit in ``meta.total``, records in ``data``, and the
next page in ``links.next``; the API echoes no page size. DataCite
documents 500 anonymous requests per 5 minutes and sends no rate-limit
headers, so the battery paces at 1.5 seconds. DataCite metadata is CC0,
so the run may keep short body excerpts.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.datacite import (
    DataCiteClient,
    DoiFilters,
    EventFilters,
    RepositoryFilters,
)
from bibliofabric.datacite.config import DataCiteSettings
from bibliofabric.exceptions import ConfigurationError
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

BASE_URL = "https://api.datacite.org"
DOIS = f"{BASE_URL}/dois"
REPOSITORIES = f"{BASE_URL}/repositories"
CLIENT_PREFIXES = f"{BASE_URL}/client-prefixes"
PREFIX_TOTALS = f"{BASE_URL}/prefixes/totals"
EVENTS = f"{BASE_URL}/events"

#: DataCite documents page[size] 1 to 1000; 1001 clamps to 1000.
DOCUMENTED_PAGE_SIZE_MAX = 1000
#: Numbered paging reaches only the first 10,000 records of a query.
DOCUMENTED_WINDOW = 10_000
#: A DataCite client account with a large DOI corpus (Zenodo), so the
#: filtered baselines differ from the unfiltered ones.
CLIENT_ID = "cern.zenodo"
#: A DataCite DOI with historical events; unfiltered /events queries stall
#: past the 60-second read timeout, so the events probe scopes to this DOI.
EVENTS_PROBE_DOI = "10.5438/0012"

HTTP_OK = 200
#: The P4 window search asks for page 10; a served page of 10 means the
#: ignored filter did not move the window.
IGNORED_FILTER_PAGE = 10
HTTP_NO_CONTENT = 204
PAGE_ONE = "1"


def _client(credentials: Mapping[str, str]) -> DataCiteClient:
    """Build a DataCiteClient; public reads need no credentials."""
    del credentials
    return DataCiteClient(DataCiteSettings(_env_file=None))


def _body(response: RecordedResponse) -> dict[str, Any]:
    body = response.json()
    return body if isinstance(body, dict) else {}


def _data(response: RecordedResponse) -> list[Any]:
    value = _body(response).get("data")
    return value if isinstance(value, list) else []


def _count(response: RecordedResponse) -> int | None:
    """Return ``meta.total``; bare arrays and 204 answers report no total."""
    value = _body(response).get("meta", {}).get("total")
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
    """DataCite reports errors by status, not in a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> None:
    """The meta block carries total, page, and totalPages, not a page size."""
    return


def _has_next_link(response: RecordedResponse) -> bool:
    links = _body(response).get("links", {})
    return links.get("next") is not None


async def _page_observation(
    note: str, page: Any, *, returned_silent: bool | None = None
) -> ClientObservation:
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        returned_silent=returned_silent,
        ids=[str(record.id) for record in page.results[:10]],
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.dois.search(DoiFilters(state="bogus"), page_size=1)
    return await _page_observation(
        "dois.search(DoiFilters(state='bogus'), page_size=1)", page
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    try:
        filters = DoiFilters(**{"clint-id": CLIENT_ID})
    except ValueError as error:
        raise ConfigurationError(
            "DoiFilters has no 'clint-id' field; the typed model cannot send "
            "the misspelt filter."
        ) from error
    async with _client(context.credentials) as client:
        page = await client.dois.search(filters, page_size=1)
    return await _page_observation(
        f"dois.search(DoiFilters(clint-id={CLIENT_ID}))", page
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.dois.search(page_size=10000)
    return await _page_observation(
        "dois.search(page_size=10000); the client clamps page_size to 1000", page
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.dois.search(page=11, page_size=1000)
    return await _page_observation("dois.search(page=11, page_size=1000)", page)


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.dois.get("10.9999/monitor-nonexistent-record")
    return ClientObservation(
        count=1,
        ids=[str(record.id)],
        note="dois.get('10.9999/monitor-nonexistent-record')",
    )


BATTERY = ApiBattery(
    api="datacite",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.5,
    license_allows_excerpt=True,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=DOIS,
                params={"state": "bogus", "page[size]": PAGE_ONE},
            ),
            baselines={"unfiltered": Req(url=DOIS, params={"page[size]": PAGE_ONE})},
            client_call=_p1_client,
            notes="Invalid value for a typed filter (state is an enum: findable, "
            "registered, draft).",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=DOIS,
                params={"clint-id": CLIENT_ID, "page[size]": PAGE_ONE},
            ),
            baselines={
                "unfiltered": Req(url=DOIS, params={"page[size]": PAGE_ONE}),
                "filtered": Req(
                    url=DOIS,
                    params={"client-id": CLIENT_ID, "page[size]": PAGE_ONE},
                ),
            },
            client_call=_p2_client,
            notes="Typo of the client-id filter key; the filtered baseline has a "
            "corpus of millions, so ignored and applied totals differ.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=DOIS, params={"page[size]": "10000"}),
            requested_size=10000,
            documented_max=DOCUMENTED_PAGE_SIZE_MAX,
            client_call=_p3_client,
            notes="Ten times the documented page[size] maximum of 1000, on the "
            "unfiltered works list whose total exceeds the request.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=DOIS,
                params={"page[number]": "11", "page[size]": "1000"},
            ),
            baselines={
                "first_page": Req(
                    url=DOIS,
                    params={"page[number]": "1", "page[size]": "1000"},
                ),
                "last_in_window_page": Req(
                    url=DOIS,
                    params={"page[number]": "10", "page[size]": "1000"},
                ),
            },
            window=DOCUMENTED_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Page 11 at size 1000 reaches past record 10,000; DataCite "
            "answers it with page 10 again, and the client guards that "
            "combination with a ConfigurationError.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{DOIS}/10.9999%2Fmonitor-nonexistent-record"),
            client_call=_p5_client,
            notes="Syntactically valid, unregistered DOI; the live route answers "
            "404 with a JSON:API errors body.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=DOIS, params={"page[size]": PAGE_ONE}),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)


async def _send(context: ProbeContext, ref: str, req: Req) -> RecordedResponse:
    outcome = await context.client.send(ref, req)
    if outcome.response is None:
        raise RuntimeError("transport_error")
    return outcome.response


async def _repeat_paging_raw(context: ProbeContext) -> Observation:
    """Bare probe of page[number]=11 answering page 10 again."""
    response = await _send(
        context,
        "datacite.repeat-paging.raw",
        Req(url=DOIS, params={"page[size]": "1000", "page[number]": "11"}),
    )
    status = response.status_code
    meta = _body(response).get("meta", {})
    served_page = meta.get("page")
    reproduced = None
    if status == HTTP_OK and isinstance(served_page, int):
        reproduced = served_page == IGNORED_FILTER_PAGE
    return Observation(
        reproduced=reproduced,
        details={"status": status, "requested_page": 11, "meta_page": served_page},
    )


async def _repeat_paging_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.dois.search(page=11, page_size=1000)
    return await _page_observation("dois.search(page=11, page_size=1000)", page)


async def _ignored_filter_raw(context: ProbeContext) -> Observation:
    """Bare probe of a misspelt filter key answering the unfiltered total."""
    plain = await _send(
        context,
        "datacite.ignored-filter.raw.plain",
        Req(url=DOIS, params={"page[size]": PAGE_ONE}),
    )
    correct = await _send(
        context,
        "datacite.ignored-filter.raw.correct",
        Req(url=DOIS, params={"client-id": CLIENT_ID, "page[size]": PAGE_ONE}),
    )
    typo = await _send(
        context,
        "datacite.ignored-filter.raw.typo",
        Req(url=DOIS, params={"clint-id": CLIENT_ID, "page[size]": PAGE_ONE}),
    )
    total_plain = _count(plain)
    total_correct = _count(correct)
    total_typo = _count(typo)
    reproduced = None
    if (
        plain.status_code == HTTP_OK
        and correct.status_code == HTTP_OK
        and typo.status_code == HTTP_OK
    ):
        reproduced = bool(
            total_plain
            and total_correct is not None
            and total_typo is not None
            and total_correct < total_plain
            # The totals move by 10% while DataCite reindexes, so ask which
            # of the two the typo total is nearer to, not whether it is equal.
            and total_typo > (total_plain + total_correct) / 2
        )
    return Observation(
        reproduced=reproduced,
        details={
            "count": total_typo,
            "plain_total": total_plain,
            "correct_total": total_correct,
            "typo_total": total_typo,
        },
    )


async def _ignored_filter_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.dois.search(params={"clint-id": CLIENT_ID}, page_size=1)
    return await _page_observation(
        f"dois.search(params={{'clint-id': {CLIENT_ID!r}}})",
        page,
    )


async def _false_empty_raw(context: ProbeContext) -> Observation:
    """Bare probe of query=arxiv plus year=2024 on /repositories selecting nothing."""
    alone = await _send(
        context,
        "datacite.false-empty.raw.alone",
        Req(url=REPOSITORIES, params={"query": "arxiv", "page[size]": PAGE_ONE}),
    )
    combined = await _send(
        context,
        "datacite.false-empty.raw.combined",
        Req(
            url=REPOSITORIES,
            params={"query": "arxiv", "year": "2024", "page[size]": PAGE_ONE},
        ),
    )
    total_alone = _count(alone)
    total_combined = _count(combined)
    reproduced = None
    if alone.status_code == HTTP_OK and combined.status_code == HTTP_OK:
        reproduced = bool(total_alone and total_combined == 0)
    return Observation(
        reproduced=reproduced,
        details={
            "count": total_combined,
            "alone_total": total_alone,
            "combined_total": total_combined,
        },
    )


async def _false_empty_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.repositories.search(
            RepositoryFilters(year="2024"), query="arxiv", page_size=1
        )
    return await _page_observation(
        "repositories.search(RepositoryFilters(year='2024'), query='arxiv')",
        page,
        returned_silent=(page.total == 0),
    )


async def _sparse_fieldsets_raw(context: ProbeContext) -> Observation:
    """Bare probe of fields[dois]=resourceTypeGeneral returning empty attributes."""
    response = await _send(
        context,
        "datacite.sparse-fieldsets.raw",
        Req(
            url=DOIS,
            params={"fields[dois]": "resourceTypeGeneral", "page[size]": PAGE_ONE},
        ),
    )
    records = _data(response)
    attributes = (
        records[0].get("attributes")
        if records and isinstance(records[0], dict)
        else None
    )
    reproduced = None
    if response.status_code == HTTP_OK and isinstance(attributes, dict):
        reproduced = "resourceTypeGeneral" not in attributes or not attributes
    return Observation(
        reproduced=reproduced,
        details={
            "status": response.status_code,
            "attribute_keys": sorted(attributes or {}),
        },
    )


async def _sparse_fieldsets_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.dois.search(select=["resourceTypeGeneral"], page_size=1)
    silent = bool(page.results) and getattr(page.results[0], "types", None) is None
    return await _page_observation(
        "dois.search(select=['resourceTypeGeneral'], page_size=1)",
        page,
        returned_silent=silent,
    )


async def _totals_without_client_raw(context: ProbeContext) -> Observation:
    """Bare probe of /prefixes/totals answering 204 without a client-id."""
    without = await _send(
        context, "datacite.totals-without-client.raw", Req(url=PREFIX_TOTALS)
    )
    with_param = await _send(
        context,
        "datacite.totals-with-client.raw",
        Req(url=PREFIX_TOTALS, params={"client-id": CLIENT_ID}),
    )
    with_body = with_param.json() if with_param.status_code == HTTP_OK else None
    reproduced = None
    if without.status_code == HTTP_NO_CONTENT and with_param.status_code == HTTP_OK:
        reproduced = bool(isinstance(with_body, list) and with_body)
    return Observation(
        reproduced=reproduced,
        details={
            "without_status": without.status_code,
            "without_bytes": len(without.body),
            "with_status": with_param.status_code,
            "with_entries": len(with_body) if isinstance(with_body, list) else None,
        },
    )


async def _totals_without_client_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        totals = await client.prefixes.totals("")
    return ClientObservation(
        count=len(totals),
        ids=[str(entry.id) for entry in totals[:10]],
        note="prefixes.totals(''); the client rejects blank client_id before sending",
    )


async def _periodicals_raw(context: ProbeContext) -> Observation:
    """Bare probe of /repositories listing periodical accounts."""
    response = await _send(
        context,
        "datacite.periodicals.raw",
        Req(url=REPOSITORIES, params={"page[size]": "100"}),
    )
    types: set[str] = set()
    for record in _data(response):
        attributes = record.get("attributes", {}) if isinstance(record, dict) else {}
        client_type = attributes.get("clientType")
        if isinstance(client_type, str):
            types.add(client_type)
    reproduced = None
    if response.status_code == HTTP_OK and types:
        reproduced = any(kind.lower() != "repository" for kind in types)
    return Observation(
        reproduced=reproduced,
        details={"status": response.status_code, "client_types": sorted(types)},
    )


async def _periodicals_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.repositories.search(page_size=100)
    types = sorted(
        {
            record.clientType
            for record in page.results[:100]
            if record.clientType is not None
        }
    )
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        returned_silent=any(kind.lower() != "repository" for kind in types),
        ids=[str(record.id) for record in page.results[:10]],
        note=f"repositories.search(page_size=100) client types: {types}",
    )


async def _client_prefix_fields_raw(context: ProbeContext) -> Observation:
    """Bare probe of /client-prefixes records carrying only the timestamp fields."""
    response = await _send(
        context,
        "datacite.client-prefix-fields.raw",
        Req(url=CLIENT_PREFIXES, params={"page[size]": PAGE_ONE}),
    )
    records = _data(response)
    attributes = (
        records[0].get("attributes", {})
        if records and isinstance(records[0], dict)
        else {}
    )
    relationships = (
        records[0].get("relationships", {})
        if records and isinstance(records[0], dict)
        else {}
    )
    reproduced = None
    if response.status_code == HTTP_OK and isinstance(attributes, dict):
        only_timestamps = set(attributes) <= {"createdAt", "updatedAt"}
        reproduced = bool(only_timestamps and relationships)
    return Observation(
        reproduced=reproduced,
        details={
            "status": response.status_code,
            "attribute_keys": sorted(attributes),
            "relationship_keys": sorted(relationships),
        },
    )


async def _client_prefix_fields_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.client_prefixes.search(page_size=1)
    silent = bool(page.results) and not getattr(page.results[0], "prefix", None)
    return await _page_observation(
        "client_prefixes.search(page_size=1)", page, returned_silent=silent
    )


async def _events_typo_date_raw(context: ProbeContext) -> Observation:
    """Bare probe of filtered /events records for the occured-at typo spelling."""
    response = await _send(
        context,
        "datacite.events-typo-date.raw",
        Req(
            url=EVENTS,
            params={
                "doi": EVENTS_PROBE_DOI,
                "page[size]": "5",
                "sort": "created",
            },
        ),
    )
    keys: set[str] = set()
    for record in _data(response):
        attributes = record.get("attributes", {}) if isinstance(record, dict) else {}
        keys.update(str(key) for key in attributes)
    reproduced = None
    if response.status_code == HTTP_OK and keys:
        reproduced = "occured-at" in keys
    return Observation(
        reproduced=reproduced,
        details={
            "status": response.status_code,
            "attribute_keys_sample": sorted(keys)[:20],
        },
    )


async def _events_typo_date_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.events.search(
            EventFilters(doi=EVENTS_PROBE_DOI),
            page_size=5,
            sort="created",
        )
    silent = bool(page.results) and any(
        getattr(record, "occurred_at", None) is None for record in page.results
    )
    return await _page_observation(
        f"events.search(EventFilters(doi={EVENTS_PROBE_DOI!r}), page_size=5, sort='created')",
        page,
        returned_silent=silent,
    )


TARGETED = [
    TargetedProbe(
        probe_id="datacite.repeat-paging",
        api="datacite",
        item_ids=["datacite-02"],
        description=(
            "Numbered paging stalls at 10,000 records: page[number]=11 at "
            "page[size]=1000 answers page 10 again with HTTP 200."
        ),
        expected_upstream_defect=(
            "The meta.page of the answer is 10, not the requested 11, so a "
            "harvester sees duplicates and never reaches record 10,001."
        ),
        raw=_repeat_paging_raw,
        client=_repeat_paging_client,
        expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
    ),
    TargetedProbe(
        probe_id="datacite.ignored-filter",
        api="datacite",
        item_ids=["datacite-04"],
        description=(
            "A misspelt filter parameter (clint-id instead of client-id) is "
            "silently ignored and the request returns an unfiltered result."
        ),
        expected_upstream_defect=(
            "The totals of the typo request and the correct request are equal "
            "at HTTP 200."
        ),
        raw=_ignored_filter_raw,
        client=_ignored_filter_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="datacite.false-empty",
        api="datacite",
        item_ids=["datacite-05"],
        description=(
            "query=arxiv on /repositories matches records, and adding "
            "year=2024 to the same query returns zero with HTTP 200."
        ),
        expected_upstream_defect=(
            "The combined filter choices select nothing silently: the answer "
            "is an empty result at HTTP 200 while the query alone matches."
        ),
        raw=_false_empty_raw,
        client=_false_empty_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="datacite.sparse-fieldsets",
        api="datacite",
        item_ids=["datacite-07"],
        description=(
            "fields[dois]=resourceTypeGeneral silently drops the requested "
            "attribute and returns records with empty attributes."
        ),
        expected_upstream_defect=(
            "The answer carries HTTP 200 but no usable resourceTypeGeneral "
            "value on the records."
        ),
        raw=_sparse_fieldsets_raw,
        client=_sparse_fieldsets_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="datacite.totals-without-client",
        api="datacite",
        item_ids=["datacite-12"],
        description=(
            "GET /prefixes/totals answers 204 No Content without a client-id "
            "parameter and a JSON array when one is present."
        ),
        expected_upstream_defect=(
            "The same route answers 204 with an empty body or a 200 array "
            "depending on a parameter, so a plain call looks empty rather "
            "than rejected."
        ),
        raw=_totals_without_client_raw,
        client=_totals_without_client_client,
        expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
    ),
    TargetedProbe(
        probe_id="datacite.periodicals-in-repositories",
        api="datacite",
        item_ids=["datacite-14"],
        description=(
            "/repositories is an alias of /clients that also serves "
            "periodical accounts, so repository listings include periodicals."
        ),
        expected_upstream_defect=(
            "The page carries accounts whose clientType is not repository, "
            "for example periodicals."
        ),
        raw=_periodicals_raw,
        client=_periodicals_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="datacite.client-prefix-fields",
        api="datacite",
        item_ids=["datacite-15"],
        description=(
            "/client-prefixes records carry only createdAt and updatedAt; "
            "prefix, client, and provider sit in relationships."
        ),
        expected_upstream_defect=(
            "The attributes block of the record names no prefix value, so a "
            "record-level reader finds nothing without following the "
            "relationships."
        ),
        raw=_client_prefix_fields_raw,
        client=_client_prefix_fields_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="datacite.events-typo-date",
        api="datacite",
        item_ids=["datacite-16"],
        description=(
            f"/events records (filtered to doi={EVENTS_PROBE_DOI}) use "
            "hyphenated attribute names and the spec spells the date "
            "occured-at; old records carry that spelling."
        ),
        expected_upstream_defect=(
            f"Records on the created-sorted first page for doi={EVENTS_PROBE_DOI} "
            "carry an occured-at attribute key that no reader of occurred-at finds."
        ),
        raw=_events_typo_date_raw,
        client=_events_typo_date_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
]
