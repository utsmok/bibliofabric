"""The Dryad conformance battery and targeted probes.

The battery runs on the ``/api/v2/datasets`` browse route, the route a
harvest uses. Dryad reports errors by HTTP status, so the battery uses
HTTP_STATUS. The reads need no credential.
"""

from collections.abc import Mapping
from urllib.parse import quote

from bibliofabric.dryad import (
    DryadBrowseFilters,
    DryadClient,
    DryadDataset,
    DryadSettings,
)
from bibliofabric.paging import Page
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

BASE_URL = "https://datadryad.org/api/v2"
DATASETS = f"{BASE_URL}/datasets"

#: The documentation names per_page 100 as the maximum.
DOCUMENTED_PER_PAGE_MAX = 100

#: Numeric file id that does not exist on the host (checked live).
MISSING_DATASET_DOI = "doi:10.5061/dryad.9x9x9x9x9"

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200

#: A file id observed during the run; raw sets it from the live record and
#: the client leg parses the same link.
LAST_FILE_ID = "1"
_last_file_id_box = [LAST_FILE_ID]


def _embedded_lists(response: RecordedResponse) -> list[list[dict]]:
    body = response.json()
    embedded = body.get("_embedded") if isinstance(body, dict) else None
    lists = []
    if isinstance(embedded, dict):
        lists.extend(
            [item for item in value if isinstance(item, dict)]
            for value in embedded.values()
            if isinstance(value, list)
        )
    return lists


def _record_id(record: dict) -> str | None:
    """Identifier of a HAL record: identifier field or _links.self tail."""
    value = record.get("identifier")
    if value:
        return str(value)
    links = record.get("_links")
    href = links.get("self", {}).get("href") if isinstance(links, dict) else None
    return str(href).rsplit("/", 1)[-1] if href else None


def _count(response: RecordedResponse) -> int | None:
    body = response.json()
    value = body.get("total") if isinstance(body, dict) else None
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    ids = []
    for records in _embedded_lists(response):
        for record in records:
            value = _record_id(record)
            if value:
                ids.append(value)
    return ids


def _native_error(response: RecordedResponse) -> None:
    """Dryad reports errors by status, not in a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    """Dryad echoes the requested per_page in _links.self, not the clamp."""
    body = response.json()
    links = body.get("_links") if isinstance(body, dict) else None
    href = links.get("self", {}).get("href") if isinstance(links, dict) else None
    if not href or "per_page=" not in str(href):
        return None
    tail = str(href).split("per_page=", 1)[1]
    digits = ""
    for char in tail:
        if not char.isdigit():
            break
        digits += char
    return int(digits) if digits else None


def _has_next_link(response: RecordedResponse) -> bool:
    body = response.json()
    links = body.get("_links") if isinstance(body, dict) else None
    return isinstance(links, dict) and links.get("next") is not None


def _client(credentials: Mapping[str, str]) -> DryadClient:
    """Build a DryadClient forwarding ``DRYAD_CLIENT_ID`` / ``DRYAD_CLIENT_SECRET``."""
    return DryadClient(
        DryadSettings(_env_file=None),
        client_id=credentials.get("DRYAD_CLIENT_ID") or None,
        client_secret=credentials.get("DRYAD_CLIENT_SECRET") or None,
    )


async def _page_observation(note: str, page: Page[DryadDataset]) -> ClientObservation:
    ids = [str(record.identifier) for record in page.results]
    total = page.total
    return ClientObservation(
        count=total if isinstance(total, int) else len(ids),
        returned_count=len(page.results),
        ids=ids,
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    """The filter models send values as given, so the bad value travels."""
    async with _client(context.credentials) as client:
        page = await client.datasets.browse(
            filters=DryadBrowseFilters(curation_status="notastatus"), page_size=1
        )
    return await _page_observation("datasets.browse(curationStatus=notastatus)", page)


async def _p2_client(context: ProbeContext) -> ClientObservation:
    """The filter model drops the misspelled key, so nothing is sent."""
    async with _client(context.credentials) as client:
        page = await client.datasets.browse(
            filters=DryadBrowseFilters.model_validate({"curationStatuss": "Published"}),
            page_size=1,
        )
    return await _page_observation(
        "datasets.browse(curationStatuss dropped client-side)", page
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client clamps page_size to 100 before sending."""
    async with _client(context.credentials) as client:
        page = await client.datasets.browse(page_size=1000)
    return await _page_observation("datasets.browse(page_size=1000)", page)


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """The client maps the 404 of a missing dataset to NotFoundError."""
    async with _client(context.credentials) as client:
        record = await client.datasets.get(MISSING_DATASET_DOI)
    return ClientObservation(
        count=1, ids=[str(record.identifier)], note="datasets.get(missing)"
    )


async def _page_zero_raw(context: ProbeContext) -> Observation:
    """Bare probe of page=0 aliasing page 1 (dryad-02)."""
    zero = await context.client.send(
        "dryad.page-zero-aliases-one.zero",
        Req(url=DATASETS, params={"page": "0", "per_page": "3"}),
    )
    one = await context.client.send(
        "dryad.page-zero-aliases-one.one",
        Req(url=DATASETS, params={"page": "1", "per_page": "3"}),
    )
    if zero.response is None or one.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    if zero.response.status_code != HTTP_OK or one.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={
                "status_zero": zero.response.status_code,
                "status_one": one.response.status_code,
            },
        )
    ids_zero = _ids(zero.response)
    ids_one = _ids(one.response)
    body = zero.response.json()
    next_href = body.get("_links", {}).get("next", {}).get("href", "")
    reproduced = bool(ids_zero) and ids_zero == ids_one and "page=2" in str(next_href)
    return Observation(
        reproduced=reproduced,
        details={
            "count": len(ids_zero),
            "identical": ids_zero == ids_one,
            "next_href": str(next_href),
        },
    )


async def _page_zero_client(context: ProbeContext) -> ClientObservation:
    """The client raises on page=0 because its page numbers start at 1."""
    async with _client(context.credentials) as client:
        page = await client.datasets.browse(
            filters=DryadBrowseFilters(), page=0, page_size=3
        )
    return await _page_observation("datasets.browse(page=0)", page)


async def _file_no_id_raw(context: ProbeContext) -> Observation:
    """Bare probe of file records without an id field (dryad-05)."""
    datasets = await context.client.send(
        "dryad.file-record-no-id-field.datasets",
        Req(url=DATASETS, params={"page": "1", "per_page": "1"}),
    )
    if datasets.response is None or datasets.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None, details={"problem": "datasets_list_unavailable"}
        )
    dataset_ids = _ids(datasets.response)
    if not dataset_ids:
        return Observation(reproduced=None, details={"problem": "no_datasets"})
    doi = quote(dataset_ids[0], safe="")
    versions = await context.client.send(
        "dryad.file-record-no-id-field.versions",
        Req(
            url=f"{BASE_URL}/datasets/{doi}/versions",
            params={"page": "1", "per_page": "1"},
        ),
    )
    if versions.response is None or versions.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None, details={"problem": "versions_list_unavailable"}
        )
    version_ids = _ids(versions.response)
    if not version_ids:
        return Observation(reproduced=None, details={"problem": "no_versions"})
    files = await context.client.send(
        "dryad.file-record-no-id-field.version-files",
        Req(
            url=f"{BASE_URL}/versions/{version_ids[0]}/files",
            params={"page": "1", "per_page": "1"},
        ),
    )
    if files.response is None or files.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None, details={"problem": "files_list_unavailable"}
        )
    file_records = [
        record for records in _embedded_lists(files.response) for record in records
    ]
    if not file_records:
        return Observation(reproduced=None, details={"problem": "no_files"})
    record = file_records[0]
    links = record.get("_links", {})
    href = str(links.get("self", {}).get("href", ""))
    link_id = href.rsplit("/", 1)[-1] if "/files/" in href else None
    reproduced = "id" not in record and link_id is not None
    if link_id is not None:
        _last_file_id_box[0] = str(link_id)
    return Observation(
        reproduced=reproduced,
        details={"link_id": link_id, "has_id_field": "id" in record},
    )


async def _file_no_id_client(context: ProbeContext) -> ClientObservation:
    """The client parses the file id out of the _links.self href."""
    known_file_id = _last_file_id_box[0] or LAST_FILE_ID
    async with _client(context.credentials) as client:
        record = await client.files.get(known_file_id)
    return ClientObservation(
        count=1,
        ids=[str(record.id)],
        note="files.get(known); id parsed from _links.self",
    )


async def _reports_empty_raw(context: ProbeContext) -> Observation:
    """Bare probe of the intermittently empty report index (dryad-09)."""
    outcome = await context.client.send(
        "dryad.reports-intermittent-empty.raw", Req(url=f"{BASE_URL}/reports")
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    if outcome.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None, details={"status": outcome.response.status_code}
        )
    links = outcome.response.json().get("_links", {})
    reports = links.get("reports", [])
    # Entries carry only an href; the report name is its last path segment.
    names = [
        name
        for entry in reports
        if isinstance(entry, dict)
        and (name := entry.get("href", "").rstrip("/").rsplit("/", 1)[-1])
    ]
    return Observation(
        reproduced=not names,
        details={"count": len(names), "names": names[:8]},
    )


async def _reports_empty_client(context: ProbeContext) -> ClientObservation:
    """reports.names() returns whatever arrived, [] when the index is empty."""
    async with _client(context.credentials) as client:
        names = await client.reports.names()
    return ClientObservation(
        count=len(names),
        ids=[str(name) for name in names[:20]],
        note="reports.names()",
        returned_silent=not names,
    )


async def _unknown_param_raw(context: ProbeContext) -> Observation:
    """Bare probe of ignored unknown query parameters (dryad-12)."""
    plain = await context.client.send(
        "dryad.unknown-param-ignored.plain", Req(url=DATASETS, params={"per_page": "5"})
    )
    bogus = await context.client.send(
        "dryad.unknown-param-ignored.bogus",
        Req(url=DATASETS, params={"per_page": "5", "bogus": "1"}),
    )
    if plain.response is None or bogus.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    if plain.response.status_code != HTTP_OK or bogus.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={
                "status_plain": plain.response.status_code,
                "status_bogus": bogus.response.status_code,
            },
        )
    reproduced = _ids(plain.response) == _ids(bogus.response)
    return Observation(
        reproduced=reproduced,
        details={"count": len(_ids(bogus.response)), "identical": reproduced},
    )


BATTERY = ApiBattery(
    api="dryad",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    # Anonymous callers may send 30 requests per minute.
    min_interval=2.5,
    # Dryad metadata is CC0.
    license_allows_excerpt=True,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=DATASETS,
                params={"curationStatus": "notastatus", "per_page": "20"},
            ),
            baselines={"unfiltered": Req(url=DATASETS, params={"per_page": "20"})},
            client_call=_p1_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
            notes="Invalid enum value for the typed curationStatus filter.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=DATASETS,
                params={"curationStatuss": "Published", "per_page": "20"},
            ),
            baselines={
                "unfiltered": Req(url=DATASETS, params={"per_page": "20"}),
                "filtered": Req(
                    url=DATASETS,
                    params={"curationStatus": "Published", "per_page": "20"},
                ),
            },
            client_call=_p2_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
            notes="Misspelled curationStatus key; the client's model drops it before sending.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=DATASETS, params={"per_page": "1000"}),
            requested_size=1000,
            documented_max=DOCUMENTED_PER_PAGE_MAX,
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="per_page=1000 is 10x the documented cap of 100; the clamp echoes the requested value.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=DATASETS),
            na_reason="No documented paging window on Dryad list routes.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=f"{BASE_URL}/datasets/{quote(MISSING_DATASET_DOI, safe='')}"
            ),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Well-formed Dryad DOI that does not exist (checked live).",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=DATASETS, params={"per_page": "1"}),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="dryad.page-zero-aliases-one",
        api="dryad",
        item_ids=["dryad-02"],
        description="page=0 answers page 1's records and that page's next link points at page=2.",
        expected_upstream_defect=(
            "Page numbers start at 1 but page=0 aliases page 1, so a walk that "
            "visits both stores the first page twice."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
        raw=_page_zero_raw,
        client=_page_zero_client,
    ),
    TargetedProbe(
        probe_id="dryad.file-record-no-id-field",
        api="dryad",
        item_ids=["dryad-05"],
        description="File records carry no id field; the numeric id is the tail of _links.self.href.",
        expected_upstream_defect=(
            "A /files/{id} record exposes no id field; consumers reading .id "
            "store null identifiers."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
        raw=_file_no_id_raw,
        client=_file_no_id_client,
    ),
    TargetedProbe(
        probe_id="dryad.reports-intermittent-empty",
        api="dryad",
        item_ids=["dryad-09"],
        description="The /reports index intermittently answers an empty list.",
        expected_upstream_defect=(
            "The multi-node report index sometimes answers an empty list where "
            "minutes earlier it answered five names."
        ),
        # Expected client outcome assumes the defect is present: names() then
        # returns the empty list without an error. On runs where the index
        # answers its five names, the classifier records a correct return and
        # matched is False because the raw probe is not reproduced.
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
        raw=_reports_empty_raw,
        client=_reports_empty_client,
        repeats=3,
        intermittent=True,
    ),
    TargetedProbe(
        probe_id="dryad.unknown-param-ignored",
        api="dryad",
        item_ids=["dryad-12"],
        description="Unknown query parameters are ignored; a typo returns an unfiltered result.",
        expected_upstream_defect=(
            "The list routes do not reject unknown parameters, so a misspelled "
            "filter silently returns the unfiltered list."
        ),
        raw=_unknown_param_raw,
        client=None,
    ),
]
