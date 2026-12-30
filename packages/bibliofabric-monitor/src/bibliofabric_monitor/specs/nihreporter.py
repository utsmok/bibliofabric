"""The NIH RePORTER battery and targeted probes.

RePORTER signals errors with HTTP statuses (400 with a JSON message body
for bad criteria, including an offset past 9,999), so the convention is
HTTP_STATUS and ``native_error`` always reports None. Search is a POST
whose body is ``{"criteria": {...}, "offset": n, "limit": n}``; answers
wrap in ``meta`` with totals and ``results`` records, so the battery
reads results ids from the unwrapped array. Deep-offset probes stay near
the 9,999 boundary because farther offsets change the answer class.
Metadata is not CC0, so body excerpts stay off.
"""

import re
from collections.abc import Mapping

from bibliofabric.nihreporter import NihReporterClient, PublicationFilters
from bibliofabric.nihreporter.config import NihReporterSettings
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

BASE_URL = "https://api.reporter.nih.gov/v2"
PROJECTS_SEARCH = f"{BASE_URL}/projects/search"
PUBLICATIONS_SEARCH = f"{BASE_URL}/publications/search"

#: offset + limit may not exceed 9,999.
OFFSET_WINDOW = 10_000

#: A project with 10 records. ``core_project_nums`` is not a projects
#: criterion: the route ignores it and answers the whole database.
SMALL_PROJECT = "5R01CA071672*"

#: One answer carries at most 50 records through this client.
DOCUMENTED_PAGE_SIZE_MAX = 50

#: A broad projects query whose total comfortably exceeds any probe page.
BROAD_QUERY = "cancer"

#: A fiscal year whose project count exceeds one page (85132 live).
FISCAL_YEAR = 2023

#: Application id of project R01GM031030 (fiscal year 2020). On 6 December
#: 2026 its publications answer held 200 records across many unrelated core
#: projects; both legs of the appl-ids-family probe use this same id.
FAMILY_APPL_ID = 9959416

#: A NIH core project number is activity code, IC code, and serial, for
#: example Z01DE000712: activity Z01, IC DE, serial 000712. Intramural
#: renumberings use three-letter activity codes (ZIA, ZIK).
_CORE_PROJECT_NUM = re.compile(r"^(?:[A-Z]\d{2}|[A-Z]{3})(?P<serial>[A-Z]{2}\d.*)$")


def _serial_part(core_project_num: str) -> str:
    """Strip the activity code so one intramural project's renumberings
    (Z01DE000712, ZIADE000712, ZIKDE000712) compare equal."""
    match = _CORE_PROJECT_NUM.match(core_project_num.strip().upper())
    return match.group("serial") if match else core_project_num


def _results(response: RecordedResponse) -> list:
    body = response.json()
    if isinstance(body, dict):
        results = body.get("results")
        if isinstance(results, list):
            return results
    return []


def _count(response: RecordedResponse) -> int | None:
    body = response.json()
    if isinstance(body, dict):
        meta = body.get("meta")
        if isinstance(meta, dict):
            total = meta.get("total")
            if isinstance(total, int):
                return total
    return len(_results(response))


def _ids(response: RecordedResponse) -> list[str]:
    values: list[str] = []
    for record in _results(response):
        if isinstance(record, dict):
            for key in ("appl_id", "pmid", "project_num", "core_project_num"):
                if record.get(key) is not None:
                    values.append(str(record[key]))
                    break
    return values


def _native_error(response: RecordedResponse) -> str | None:
    """Errors arrive with HTTP statuses; the 400 body is a plain message."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> NihReporterClient:
    return NihReporterClient(NihReporterSettings(_env_file=None))


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.projects.search(
            filters={"fiscal_years": [1500]}, page_size=1
        )
    return ClientObservation(
        count=page.total,
        ids=[str(record.appl_id) for record in page.results[:5]],
        note="projects.search is the only lookup route; get() is unsupported",
    )


async def _offset_wrap_raw(context: ProbeContext) -> Observation:
    """Small total + offset 9999: wrap to page 1, empty page, or error?"""
    known = await context.client.send(
        "nihreporter.offset-wrap.raw-known",
        Req(
            url=PROJECTS_SEARCH,
            method="POST",
            json={
                "criteria": {"project_nums": [SMALL_PROJECT]},
                "offset": 0,
                "limit": 1,
            },
        ),
    )
    if known.response is None or known.response.status_code != HTTP_OK:
        status = known.response.status_code if known.response else None
        return Observation(
            reproduced=None,
            details={"problem": "transport_or_status", "status": status},
        )
    first_ids = _ids(known.response)
    wrapped = await context.client.send(
        "nihreporter.offset-wrap.raw-wrapped",
        Req(
            url=PROJECTS_SEARCH,
            method="POST",
            json={
                "criteria": {"project_nums": [SMALL_PROJECT]},
                "offset": 9999,
                "limit": 1,
            },
        ),
    )
    if wrapped.response is None or wrapped.response.status_code != HTTP_OK:
        status = wrapped.response.status_code if wrapped.response else None
        return Observation(
            reproduced=reproduced_wrap(first_ids, None, status),
            details={
                "status_known": known.response.status_code,
                "ids_known": first_ids,
                "status_wrapped": status,
            },
        )
    wrapped_ids = _ids(wrapped.response)
    return Observation(
        reproduced=reproduced_wrap(
            first_ids, wrapped_ids, wrapped.response.status_code
        ),
        details={
            "status_known": known.response.status_code,
            "ids_known": first_ids,
            "status_wrapped": wrapped.response.status_code,
            "ids_wrapped": wrapped_ids,
        },
    )


_SERVER_ERROR_MIN = 500
_INCONCLUSIVE_STATUSES = frozenset({401, 403, 429})


def reproduced_wrap(
    first_ids: list[str], wrapped_ids: list[str] | None, status: int | None
) -> bool | None:
    """True only when the deep offset repeats the first page's records."""
    if (
        status is None
        or status >= _SERVER_ERROR_MIN
        or status in _INCONCLUSIVE_STATUSES
    ):
        return None
    if status != HTTP_OK:
        return False
    if wrapped_ids is None:
        return None
    if not first_ids:
        return None
    return bool(set(first_ids) & set(wrapped_ids))


async def _p4_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.projects.search(
            filters={"fiscal_years": [FISCAL_YEAR]}, page=301, page_size=50
        )
    return ClientObservation(
        count=page.total,
        ids=[str(record.appl_id) for record in page.results[:5]],
        note="projects.search(page=301, page_size=50) computes offset 15000 "
        "past PROJECTS_MAX_OFFSET (14,999); raises ConfigurationError locally",
    )


async def _offset_wrap_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.projects.search(
            filters={"project_nums": [SMALL_PROJECT]}, page=10000, page_size=1
        )
    return ClientObservation(
        count=page.total,
        ids=[str(record.appl_id) for record in page.results[:5]],
        note="projects.search(page=10000, page_size=1) computes offset 9999 "
        "past a 10-record total",
    )


async def _unknown_criteria_raw(context: ProbeContext) -> Observation:
    """bogus_field and a misspelled real key leave the total unchanged."""
    base = await context.client.send(
        "nihreporter.unknown-criteria.raw-base",
        Req(
            url=PROJECTS_SEARCH,
            method="POST",
            json={"criteria": {"fiscal_years": [FISCAL_YEAR]}, "offset": 0, "limit": 1},
        ),
    )
    bogus = await context.client.send(
        "nihreporter.unknown-criteria.raw-bogus",
        Req(
            url=PROJECTS_SEARCH,
            method="POST",
            json={
                "criteria": {"bogus_field": 1, "fiscal_years": [FISCAL_YEAR]},
                "offset": 0,
                "limit": 1,
            },
        ),
    )
    misspelled = await context.client.send(
        "nihreporter.unknown-criteria.raw-misspelled",
        Req(
            url=PROJECTS_SEARCH,
            method="POST",
            json={"criteria": {"fiscal_yer": [FISCAL_YEAR]}, "offset": 0, "limit": 1},
        ),
    )
    if base.response is None or bogus.response is None or misspelled.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    base_total = _count(base.response)
    bogus_total = _count(bogus.response)
    misspelled_total = _count(misspelled.response)
    return Observation(
        reproduced=(
            base.response.status_code == HTTP_OK
            and bogus.response.status_code == HTTP_OK
            and misspelled.response.status_code == HTTP_OK
            and base_total is not None
            and bogus_total == base_total
            and misspelled_total is not None
            and misspelled_total > base_total
        ),
        details={
            "total_base": base_total,
            "total_bogus": bogus_total,
            "total_misspelled": misspelled_total,
            "status_misspelled": misspelled.response.status_code,
        },
    )


async def _publications_search_ignored_raw(context: ProbeContext) -> Observation:
    """criteria.publications_search as a string is loud; as an object silent."""
    base = await context.client.send(
        "nihreporter.pub-search.raw-base",
        Req(
            url=PROJECTS_SEARCH,
            method="POST",
            json={"criteria": {}, "offset": 0, "limit": 1},
        ),
    )
    string_form = await context.client.send(
        "nihreporter.pub-search.raw-string",
        Req(
            url=PROJECTS_SEARCH,
            method="POST",
            json={
                "criteria": {"publications_search": "26657764"},
                "offset": 0,
                "limit": 1,
            },
        ),
    )
    object_form = await context.client.send(
        "nihreporter.pub-search.raw-object",
        Req(
            url=PROJECTS_SEARCH,
            method="POST",
            json={
                "criteria": {"publications_search": {"pmids": [26657764]}},
                "offset": 0,
                "limit": 1,
            },
        ),
    )
    if (
        base.response is None
        or string_form.response is None
        or object_form.response is None
    ):
        return Observation(reproduced=None, details={"problem": "transport_error"})
    base_total = _count(base.response)
    object_total = _count(object_form.response)
    return Observation(
        reproduced=(
            base_total is not None
            and object_total == base_total
            and object_form.response.status_code == HTTP_OK
        ),
        details={
            "status_string": string_form.response.status_code,
            "status_object": object_form.response.status_code,
            "total_base": base_total,
            "total_object": object_total,
        },
    )


async def _appl_ids_family_raw(context: ProbeContext) -> Observation:
    """One appl_id on publications answers the whole project family."""
    publications = await context.client.send(
        "nihreporter.appl-ids-family.raw-publications",
        Req(
            url=PUBLICATIONS_SEARCH,
            method="POST",
            json={
                "criteria": {"appl_ids": [FAMILY_APPL_ID]},
                "offset": 0,
                "limit": 100,
            },
        ),
    )
    if publications.response is None or publications.response.status_code != HTTP_OK:
        status = publications.response.status_code if publications.response else None
        return Observation(
            reproduced=None,
            details={"problem": "transport_or_status", "status": status},
        )
    records = _results(publications.response)
    if not records:
        return Observation(
            reproduced=None,
            details={"problem": "no_records", "appl_id": FAMILY_APPL_ID},
        )
    core_projects = {
        str(record.get("coreproject"))
        for record in records
        if isinstance(record, dict) and record.get("coreproject")
    }
    serial_keys = {_serial_part(core) for core in core_projects}
    return Observation(
        reproduced=len(serial_keys) > 1,
        details={
            "appl_id": FAMILY_APPL_ID,
            "count": _count(publications.response),
            "records": len(records),
            "distinct_core_project_nums": len(core_projects),
            "distinct_serial_parts": len(serial_keys),
            "core_projects": sorted(core_projects)[:10],
        },
    )


async def _appl_ids_family_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.publications.search(
            filters=PublicationFilters(appl_ids=[FAMILY_APPL_ID]), page_size=100
        )
    core_projects = {
        str(record.core_project_num)
        for record in page.results
        if record.core_project_num
    }
    serial_keys = {_serial_part(core) for core in core_projects}
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        returned_silent=len(serial_keys) > 1,
        ids=[str(record.pmid) for record in page.results[:5]],
        note=(
            f"publications.search(appl_ids=[{FAMILY_APPL_ID}]): "
            f"{len(core_projects)} distinct core projects, "
            f"{len(serial_keys)} distinct serial parts"
        ),
    )


BATTERY = ApiBattery(
    api="nihreporter",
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
            request=Req(
                url=PROJECTS_SEARCH,
                method="POST",
                json={
                    "criteria": {"fiscal_years": ["notayear"]},
                    "offset": 0,
                    "limit": 1,
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=PROJECTS_SEARCH,
                    method="POST",
                    json={
                        "criteria": {"fiscal_years": [FISCAL_YEAR]},
                        "offset": 0,
                        "limit": 1,
                    },
                )
            },
            notes="Invalid value for the typed fiscal_years filter; the API "
            "answers 400 with a JSON message naming the parameter.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=PROJECTS_SEARCH,
                method="POST",
                json={
                    "criteria": {"fiscal_years": [FISCAL_YEAR]},
                    "offest": 0,
                    "limit": 1,
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=PROJECTS_SEARCH,
                    method="POST",
                    json={"criteria": {"fiscal_years": [FISCAL_YEAR]}, "limit": 1},
                ),
                "filtered": Req(
                    url=PROJECTS_SEARCH,
                    method="POST",
                    json={
                        "criteria": {"fiscal_years": [FISCAL_YEAR]},
                        "offset": 0,
                        "limit": 1,
                    },
                ),
            },
            notes="Typo of the offset key of the POST body, on the stable "
            "fiscal-year query because the unfiltered total changes between "
            "live requests; the misspelled key should behave as offset 0.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=PROJECTS_SEARCH,
                method="POST",
                json={
                    "criteria": {"fiscal_years": [FISCAL_YEAR]},
                    "offset": 0,
                    "limit": 500,
                },
            ),
            requested_size=500,
            documented_max=DOCUMENTED_PAGE_SIZE_MAX,
            notes="Ten times the 50-record limit maximum on the fiscal-year "
            "query whose total (85132) exceeds the request; the client caps "
            "at 50 before sending.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=PROJECTS_SEARCH,
                method="POST",
                json={"criteria": {}, "offset": 9980, "limit": 20},
            ),
            baselines={
                "first_page": Req(
                    url=PROJECTS_SEARCH,
                    method="POST",
                    json={"criteria": {}, "offset": 0, "limit": 20},
                ),
                "last_in_window_page": Req(
                    url=PROJECTS_SEARCH,
                    method="POST",
                    json={"criteria": {}, "offset": 9981, "limit": 20},
                ),
                "past_window_page": Req(
                    url=PROJECTS_SEARCH,
                    method="POST",
                    json={"criteria": {}, "offset": 20000, "limit": 20},
                ),
            },
            window=OFFSET_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Offset 9980 is inside the offset window; offset 20000 "
            "passes PROJECTS_MAX_OFFSET (14,999), so the client raises "
            "ConfigurationError locally before sending.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=PROJECTS_SEARCH,
                method="POST",
                json={"criteria": {"fiscal_years": [1500]}, "offset": 0, "limit": 1},
            ),
            client_call=_p5_client,
            notes="RePORTER has no by-id route and no free-text criterion: "
            "the miss is a syntactically valid fiscal year that predates the "
            "agency, which answers total 0 with HTTP 200.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=PROJECTS_SEARCH,
                method="POST",
                json={
                    "criteria": {"fiscal_years": [FISCAL_YEAR]},
                    "offset": 0,
                    "limit": 1,
                },
            ),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="nihreporter.offset-wrap",
        api="nihreporter",
        item_ids=["nihreporter-03"],
        description=(
            "A deep offset on a small result set either wraps to the first "
            "page, which repeats records a consumer already stored, or is "
            "rejected. The 2026-12-30 live check answered 400."
        ),
        expected_upstream_defect=None,
        raw=_offset_wrap_raw,
        client=_offset_wrap_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
    TargetedProbe(
        probe_id="nihreporter.unknown-criteria",
        api="nihreporter",
        item_ids=["nihreporter-04"],
        description=(
            "Unknown criteria keys are silently ignored: bogus_field leaves "
            "the total unchanged and the misspelled fiscal_yer answers the "
            "unfiltered total where fiscal_years filters to 85132."
        ),
        expected_upstream_defect=(
            "A misspelled filter changes nothing and the consumer stores the "
            "unfiltered set as the answer to the intended query."
        ),
        raw=_unknown_criteria_raw,
        client=None,
        expected_client_outcome=None,
    ),
    TargetedProbe(
        probe_id="nihreporter.publications-search-ignored",
        api="nihreporter",
        item_ids=["nihreporter-05"],
        description=(
            "criteria.publications_search as a string answers a loud 400; as "
            "the object the OpenAPI document describes it answers 200 with "
            "the unfiltered total, so the documented criterion is ignored."
        ),
        expected_upstream_defect=(
            "The provider's own document advertises a criterion that does "
            "nothing, so a doc-following consumer silently gets unfiltered "
            "projects."
        ),
        raw=_publications_search_ignored_raw,
        client=None,
        expected_client_outcome=None,
    ),
    TargetedProbe(
        probe_id="nihreporter.appl-ids-family",
        api="nihreporter",
        item_ids=["nihreporter-07"],
        description=(
            "The appl_ids criterion on publications matches the whole project "
            "family: one application id answers records with several distinct "
            "coreproject values."
        ),
        expected_upstream_defect=(
            "A lookup keyed by application id silently returns publications "
            "of the whole family, so batch consumers get extra records."
        ),
        raw=_appl_ids_family_raw,
        client=_appl_ids_family_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
]
