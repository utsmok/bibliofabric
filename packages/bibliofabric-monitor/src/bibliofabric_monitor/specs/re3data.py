"""The re3data conformance battery and targeted probes.

The re3data API serves schema 4.0 under ``/api/v40``; the list route
answers XML (``<list><repository>``) with every match at once, has no
paging parameters and no total, returns the full catalog when unfiltered,
and silently ignores unknown filter keys at HTTP 200. Errors travel by
status with a small XML body, so the convention is HTTP_STATUS. re3data
publishes its metadata under CC0, so the run may keep short body excerpts.
"""

import xml.etree.ElementTree as ET
from collections.abc import Mapping
from typing import Any

from bibliofabric.re3data import Re3dataClient, Re3dataFilters
from bibliofabric.re3data.config import Re3dataSettings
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

BASE_URL = "https://www.re3data.org/api/v40"
LIST_ROUTE = f"{BASE_URL}/repositories"
#: Detail answers live on a singular route; the plural one 404s even for
#: real ids.
DETAIL_ROUTE = f"{BASE_URL}/repository"
LEGACY_LIST = "https://www.re3data.org/api/v1/repositories"
#: The lowest registered re3data ids, oldest records of the registry. A
#: sample of these feeds the partial-date probe.
LEGACY_ID_SAMPLE = [
    "r3d100010035",
    "r3d100010050",
    "r3d100010051",
    "r3d100010052",
    "r3d100010054",
    "r3d100010055",
    "r3d100010056",
    "r3d100010057",
    "r3d100010059",
]
#: Detail answers the partial-date probe needs before it may report a
#: definite result; ids below the sample can be unregistered (404).
LEGACY_ID_MIN_FOUND = 3

#: A re3data id below the lowest registered id (r3d100010000), verified
#: live against www.re3data.org (404).
MISSING_REPOSITORY = "r3d100000000"

#: The two repository types of the schema 4.0 vocabulary.
TYPE_INSTITUTIONAL = "institutional"
TYPE_DISCIPLINARY = "disciplinary"

HTTP_OK = 200
HTTP_NOT_FOUND = 404
#: A re3data date value with this many characters, starting with four
#: digits, is a partial date (year, or year-month).
PARTIAL_DATE_MIN = 4
PARTIAL_DATE_MAX = 7


def _client(credentials: Mapping[str, str]) -> Re3dataClient:
    """Build a Re3dataClient; the API needs no credentials."""
    del credentials
    return Re3dataClient(Re3dataSettings(_env_file=None))


def _repositories(response: RecordedResponse) -> list[Any]:
    """Return the ``<repository>`` elements of a list answer."""
    try:
        root = ET.fromstring(response.text())
    except ET.ParseError:
        return []
    return root.findall(".//repository")


def _count(response: RecordedResponse) -> int | None:
    """Return the number of matched repositories; the XML has no total."""
    if response.status_code != HTTP_OK:
        return None
    matched = _repositories(response)
    return len(matched)


def _ids(response: RecordedResponse) -> list[str]:
    return [
        str(element.text)
        for repository in _repositories(response)
        for element in [repository.find("id")]
        if element is not None and element.text
    ]


def _native_error(response: RecordedResponse) -> None:
    """Error bodies arrive with 4xx and 5xx statuses, never inside a 200 list."""
    return


def _echoed_page_size(response: RecordedResponse) -> None:
    """The list route has no paging."""
    return


def _has_next_link(response: RecordedResponse) -> bool:
    """The list route has no paging."""
    return False


async def _p2_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.repositories.search(params={"country[]": "NZL"})
    return ClientObservation(
        count=len(page),
        ids=[str(record.id) for record in page.results[:10]],
        note="repositories.search(params={'country[]': 'NZL'})",
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        await client.repository.get(MISSING_REPOSITORY)
    return ClientObservation(
        count=1,
        ids=[],
        note=f"repository.get({MISSING_REPOSITORY!r}) raises NotFoundError; "
        "this observation never materializes on success",
    )


async def _p6_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.repositories.search(Re3dataFilters(), query="test")
    return ClientObservation(
        count=len(page),
        ids=[str(record.id) for record in page.results[:10]],
        note="repositories.search(query='test')",
    )


BATTERY = ApiBattery(
    api="re3data",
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
            request=Req(url=LIST_ROUTE, params={"countries[]": "ZZZ"}),
            baselines={"unfiltered": Req(url=LIST_ROUTE)},
            notes="Invalid value for a typed filter (countries[] takes ISO "
            "3166-1 alpha-3 codes); a value outside the vocabulary answers a "
            "clean empty list compared against the full unfiltered catalog.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=LIST_ROUTE, params={"country[]": "NZL"}),
            baselines={
                "unfiltered": Req(url=LIST_ROUTE),
                "filtered": Req(url=LIST_ROUTE, params={"countries[]": "NZL"}),
            },
            client_call=_p2_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
            notes="Typo of a real filter key (country[] instead of "
            "countries[]); upstream silently ignores the unknown key at HTTP "
            "200 and returns the full unfiltered catalog.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=LIST_ROUTE, params={"query": "test"}),
            na_reason="the list route has no paging parameters; every match "
            "arrives in one response",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=LIST_ROUTE, params={"query": "test"}),
            na_reason="the list route has no paging parameters; there is no "
            "paging window",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{DETAIL_ROUTE}/{MISSING_REPOSITORY}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="A re3data id below the lowest registered id; the live "
            "route answers 404 with an HTML body.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=LIST_ROUTE, params={"query": "test"}),
            client_call=_p6_client,
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)


async def _send(context: ProbeContext, ref: str, req: Req) -> RecordedResponse:
    outcome = await context.client.send(ref, req)
    if outcome.response is None:
        raise RuntimeError("transport_error")
    return outcome.response


async def _legacy_ignored_params_raw(context: ProbeContext) -> Observation:
    """Bare probe of the v1 list route ignoring every query parameter."""
    plain = await _send(
        context, "re3data.legacy-ignored.raw.plain", Req(url=LEGACY_LIST)
    )
    filtered = await _send(
        context,
        "re3data.legacy-ignored.raw.filtered",
        Req(url=LEGACY_LIST, params={"query": "test"}),
    )
    reproduced = None
    if plain.status_code == HTTP_OK and filtered.status_code == HTTP_OK:
        reproduced = plain.body == filtered.body
    return Observation(
        reproduced=reproduced,
        details={
            "plain_status": plain.status_code,
            "filtered_status": filtered.status_code,
            "plain_sha256": plain.sha256,
            "filtered_sha256": filtered.sha256,
        },
    )


async def _comma_array_raw(context: ProbeContext) -> Observation:
    """Bare probe of comma-joined array values matching nothing."""
    comma = await _send(
        context,
        "re3data.comma-array.raw.comma",
        Req(url=LIST_ROUTE, params={"countries[]": "NZL,DEU"}),
    )
    nzl = await _send(
        context,
        "re3data.comma-array.raw.nzl",
        Req(url=LIST_ROUTE, params={"countries[]": "NZL"}),
    )
    deu = await _send(
        context,
        "re3data.comma-array.raw.deu",
        Req(url=LIST_ROUTE, params={"countries[]": "DEU"}),
    )
    reproduced = None
    statuses = (comma.status_code, nzl.status_code, deu.status_code)
    if all(status == HTTP_OK for status in statuses):
        reproduced = bool(
            _count(comma) == 0 and (_count(nzl) or 0) > 0 and (_count(deu) or 0) > 0
        )
    return Observation(
        reproduced=reproduced,
        details={
            "count": _count(comma),
            "comma_matches": _count(comma),
            "nzl_matches": _count(nzl),
            "deu_matches": _count(deu),
            "statuses": statuses,
        },
    )


async def _comma_array_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.repositories.search(Re3dataFilters(countries="NZL,DEU"))
    return ClientObservation(
        count=len(page),
        ids=[str(record.id) for record in page.results[:10]],
        note="repositories.search(Re3dataFilters(countries='NZL,DEU'))",
    )


async def _intersecting_array_raw(context: ProbeContext) -> Observation:
    """Bare probe of repeated array values intersecting instead of unioning."""
    combined = await _send(
        context,
        "re3data.intersect-array.raw.combined",
        Req(
            url=(
                f"{LIST_ROUTE}?types[]={TYPE_INSTITUTIONAL}&types[]={TYPE_DISCIPLINARY}"
            ),
        ),
    )
    alone_institutional = await _send(
        context,
        "re3data.intersect-array.raw.institutional",
        Req(url=LIST_ROUTE, params={"types[]": TYPE_INSTITUTIONAL}),
    )
    alone_disciplinary = await _send(
        context,
        "re3data.intersect-array.raw.disciplinary",
        Req(url=LIST_ROUTE, params={"types[]": TYPE_DISCIPLINARY}),
    )
    combined_count = _count(combined)
    institutional_count = _count(alone_institutional)
    disciplinary_count = _count(alone_disciplinary)
    reproduced = None
    if (
        combined.status_code == HTTP_OK
        and alone_institutional.status_code == HTTP_OK
        and alone_disciplinary.status_code == HTTP_OK
    ):
        reproduced = bool(
            institutional_count
            and disciplinary_count
            and combined_count is not None
            and combined_count < min(institutional_count, disciplinary_count)
        )
    return Observation(
        reproduced=reproduced,
        details={
            "count": combined_count,
            "combined_matches": combined_count,
            "institutional_matches": institutional_count,
            "disciplinary_matches": disciplinary_count,
        },
    )


async def _intersecting_array_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.repositories.search(
            Re3dataFilters(types=[TYPE_INSTITUTIONAL, TYPE_DISCIPLINARY])
        )
    return ClientObservation(
        count=len(page),
        ids=[str(record.id) for record in page.results[:10]],
        note="repositories.search(Re3dataFilters(types=[institutional, disciplinary]))",
    )


#: The date fields of a detail record that carry partial values.
DATE_FIELDS = ("startDate", "endDate", "entryDate", "lastUpdate")


def _partial_dates(response: RecordedResponse) -> list[str] | None:
    """Return partial date values (a year or year-month) of a detail answer.

    None means the body was not readable XML.
    """
    try:
        root = ET.fromstring(response.text())
    except ET.ParseError:
        return None
    partial: list[str] = []
    for field in DATE_FIELDS:
        for element in root.iter(field):
            value = (element.text or "").strip()
            if (
                value
                and PARTIAL_DATE_MIN <= len(value) <= PARTIAL_DATE_MAX
                and value[:4].isdigit()
            ):
                partial.append(f"{field}={value}")
    return partial


async def _partial_dates_raw(context: ProbeContext) -> Observation:
    """Bare probe of detail records carrying bare-year or year-month dates."""
    ids = LEGACY_ID_SAMPLE
    partial: list[str] = []
    fetched = 0
    statuses: list[int] = []
    for index, identifier in enumerate(ids):
        detail = await _send(
            context,
            f"re3data.partial-dates.raw.detail{index}",
            Req(url=f"{DETAIL_ROUTE}/{identifier}"),
        )
        fetched += 1
        statuses.append(detail.status_code)
        dates = _partial_dates(detail)
        if dates is None and detail.status_code == HTTP_OK:
            return Observation(
                reproduced=None,
                details={
                    "problem": "unparseable_xml",
                    "fetched": fetched,
                    "statuses": statuses,
                },
            )
        partial.extend(dates or [])
    oks = statuses.count(HTTP_OK)
    unexpected = [s for s in statuses if s not in (HTTP_OK, HTTP_NOT_FOUND)]
    if oks < LEGACY_ID_MIN_FOUND or unexpected:
        return Observation(
            reproduced=None,
            details={"fetched": fetched, "statuses": statuses},
        )
    return Observation(
        reproduced=bool(partial),
        details={"fetched": fetched, "partial_dates": partial[:10]},
    )


async def _ignored_unknown_param_raw(context: ProbeContext) -> Observation:
    """Bare probe of an unknown parameter ignored alongside a valid query."""
    plain = await _send(
        context,
        "re3data.ignored-param.raw.plain",
        Req(url=LIST_ROUTE, params={"query": "test"}),
    )
    bogus = await _send(
        context,
        "re3data.ignored-param.raw.bogus",
        Req(url=LIST_ROUTE, params={"query": "test", "bogus": "1"}),
    )
    reproduced = None
    if plain.status_code == HTTP_OK and bogus.status_code == HTTP_OK:
        reproduced = bogus.body == plain.body
    return Observation(
        reproduced=reproduced,
        details={
            "count": _count(bogus),
            "plain_status": plain.status_code,
            "bogus_status": bogus.status_code,
            "plain_matches": _count(plain),
            "bogus_matches": _count(bogus),
        },
    )


async def _ignored_unknown_param_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.repositories.search(params={"query": "test", "bogus": "1"})
    return ClientObservation(
        count=len(page),
        ids=[str(record.id) for record in page.results[:10]],
        note="repositories.search(params={'query': 'test', 'bogus': '1'})",
    )


TARGETED = [
    TargetedProbe(
        probe_id="re3data.legacy-ignored-params",
        api="re3data",
        item_ids=["re3data-01"],
        description=(
            "/api/v1/repositories ignores every query parameter; responses "
            "are byte-identical with and without filters."
        ),
        expected_upstream_defect=(
            "The query=test request returns the same bytes as the plain "
            "request, so no legacy filter can narrow a harvest. "
            "bibliofabric.re3data targets v40 only and cannot send the "
            "legacy route, so the probe has no client call."
        ),
        raw=_legacy_ignored_params_raw,
    ),
    TargetedProbe(
        probe_id="re3data.comma-array-false-empty",
        api="re3data",
        item_ids=["re3data-04"],
        description=(
            "Comma-joined array filter values match nothing: "
            "countries[]=NZL,DEU answers an empty list."
        ),
        expected_upstream_defect=(
            "The comma form answers zero matches at HTTP 200 while both "
            "spelled-alone values match records."
        ),
        raw=_comma_array_raw,
        client=_comma_array_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="re3data.intersecting-array-values",
        api="re3data",
        item_ids=["re3data-05"],
        description=(
            "Repeated values of one array filter intersect: a repository "
            "must match every value."
        ),
        expected_upstream_defect=(
            "institutional plus disciplinary matches fewer repositories "
            "than either value alone, so a caller expecting OR silently "
            "loses records."
        ),
        raw=_intersecting_array_raw,
        client=_intersecting_array_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="re3data.partial-detail-dates",
        api="re3data",
        item_ids=["re3data-06"],
        description=(
            "Detail dates can be a bare year or year-month; only full dates "
            "parse, partial values leave the model field None."
        ),
        expected_upstream_defect=None,
        raw=_partial_dates_raw,
    ),
    TargetedProbe(
        probe_id="re3data.ignored-unknown-param",
        api="re3data",
        item_ids=["re3data-08"],
        description=(
            "An unknown parameter sent alongside a valid query or filter is "
            "silently ignored and the request answers a normal 200 list."
        ),
        expected_upstream_defect=(
            "query=test&bogus=1 returns the same bytes as query=test at HTTP 200."
        ),
        raw=_ignored_unknown_param_raw,
        client=_ignored_unknown_param_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
]
