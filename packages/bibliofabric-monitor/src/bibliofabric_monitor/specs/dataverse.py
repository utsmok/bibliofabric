"""The Dataverse conformance battery and targeted probes.

The battery runs on the Dataverse search route (``/api/v1/search``), the route
a harvest uses. The target installation defaults to Harvard Dataverse
(``https://dataverse.harvard.edu/api/v1``) and can be overridden with the
``DATAVERSE_BASE_URL`` environment variable when Harvard throttles cloud IPs.
The native API reports errors by HTTP status, so the battery uses HTTP_STATUS.
``DATAVERSE_API_KEY`` is optional; when configured it is sent in the
``X-Dataverse-key`` header on all raw probes and client calls.
"""

import os
from collections.abc import Mapping
from urllib.parse import quote

from bibliofabric.dataverse import (
    DATAVERSE_KEY_HEADER,
    DataverseClient,
    DataverseSettings,
    SearchResult,
)
from bibliofabric.paging import Page
from bibliofabric_monitor.classify import ClientOutcome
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

DEFAULT_BASE_URL = "https://dataverse.harvard.edu/api/v1"


def _base_url() -> str:
    """Resolve the Dataverse monitor base URL without a trailing slash."""
    raw = os.environ.get("DATAVERSE_BASE_URL", "").strip().rstrip("/")
    return raw or DEFAULT_BASE_URL


BASE_URL = _base_url()
SEARCH = f"{BASE_URL}/search"

#: The search route documents per_page up to 1000.
DOCUMENTED_PER_PAGE_MAX = 1000

#: Free-text query that matches plenty of datasets and files, so slices of
#: every size below stay full.
QUERY = "replication"

#: Numeric file id that does not exist on the host (checked live).
MISSING_FILE_ID = "999999999"

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200


def _data(response: RecordedResponse) -> dict:
    body = response.json()
    data = body.get("data") if isinstance(body, dict) else None
    return data if isinstance(data, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    value = _data(response).get("total_count")
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    items = _data(response).get("items", [])
    ids = []
    for item in items:
        if not isinstance(item, dict):
            continue
        value = item.get("global_id") or item.get("file_id") or item.get("name")
        ids.append(str(value))
    return ids


def _native_error(response: RecordedResponse) -> None:
    """Dataverse reports errors by status, not in a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    """Use ``DATAVERSE_API_KEY`` when configured; otherwise run keyless."""
    key = (credentials.get("DATAVERSE_API_KEY") or "").strip()
    return AuthResult(headers={DATAVERSE_KEY_HEADER: key}) if key else None


def _client(credentials: Mapping[str, str]) -> DataverseClient:
    """Build a DataverseClient forwarding ``DATAVERSE_API_KEY`` and base URL."""
    return DataverseClient(
        DataverseSettings(_env_file=None),
        api_key=credentials.get("DATAVERSE_API_KEY") or None,
        base_url=f"{_base_url()}/",
    )


async def _page_observation(note: str, page: Page[SearchResult]) -> ClientObservation:
    total = page.total
    ids = [
        str(result.global_id or result.file_id or result.name)
        for result in page.results
    ]
    return ClientObservation(
        count=total if isinstance(total, int) else len(ids),
        returned_count=len(page.results),
        ids=ids,
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    """The client rejects an unknown type value before any request."""
    async with _client(context.credentials) as client:
        page = await client.search.search(query=QUERY, type="bogus", page_size=1)
    return await _page_observation("search.search(type=bogus)", page)


async def _p2_client(context: ProbeContext) -> ClientObservation:
    """The client merges extra params, so the typo reaches the API."""
    async with _client(context.credentials) as client:
        page = await client.search.search(
            query=QUERY, page_size=1, params={"typ": "dataset"}
        )
    return await _page_observation("search.search(params typ=dataset)", page)


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client clamps page_size to the dialect's 1000 before sending."""
    async with _client(context.credentials) as client:
        page = await client.search.search(query=QUERY, page_size=10000)
    return await _page_observation("search.search(page_size=10000)", page)


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """The client maps the 404 of a missing file to NotFoundError."""
    async with _client(context.credentials) as client:
        record = await client.files.get(MISSING_FILE_ID)
    return ClientObservation(
        count=1, ids=[str(record.file_id)], note="files.get(missing)"
    )


async def _file_id_nesting_raw(context: ProbeContext) -> Observation:
    """Bare probe of the nested file id of dataverse-12."""
    auth = _auth(context.credentials)
    headers = dict(auth.headers) if auth else {}
    base_url = _base_url()
    found = await context.client.send(
        "dataverse.file-id-nesting.find",
        Req(
            url=f"{base_url}/search",
            params={"q": QUERY, "type": "file", "per_page": "10"},
            headers=dict(headers),
        ),
    )
    if found.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    if found.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None, details={"status_find": found.response.status_code}
        )
    items = [
        item
        for item in _data(found.response).get("items", [])
        if isinstance(item, dict) and item.get("file_id") is not None
    ]
    chosen = next(
        (item for item in items if not item.get("restricted")),
        items[0] if items else None,
    )
    file_id = chosen.get("file_id") if chosen is not None else None
    if file_id is None:
        return Observation(
            reproduced=None, details={"problem": "no file_id in search results"}
        )
    record = await context.client.send(
        "dataverse.file-id-nesting.record",
        Req(
            url=f"{base_url}/files/{quote(str(file_id), safe='')}",
            headers=dict(headers),
        ),
    )
    if record.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    if record.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={"status_record": record.response.status_code, "file_id": file_id},
        )
    data = _data(record.response)
    data_file = data.get("dataFile")
    nested = data_file.get("id") if isinstance(data_file, dict) else None
    try:
        wanted = int(str(file_id))
    except (TypeError, ValueError):
        wanted = None
    reproduced = data.get("id") is None and nested is not None and nested == wanted
    return Observation(
        reproduced=reproduced,
        details={
            "file_id": file_id,
            "top_level_id": data.get("id"),
            "nested_id": nested,
        },
    )


async def _file_id_nesting_client(context: ProbeContext) -> ClientObservation:
    """The client reads the id from the nested dataFile object."""
    async with _client(context.credentials) as client:
        page = await client.search.search(query=QUERY, type="file", page_size=10)
        file_id = next(
            (
                item.file_id
                for item in page.results
                if item.file_id is not None and item.restricted is not True
            ),
            next(
                (item.file_id for item in page.results if item.file_id is not None),
                None,
            ),
        )
        if file_id is None:
            return ClientObservation(
                count=0, note="search(type='file') returned no file_id"
            )
        record = await client.files.get(file_id)
    return ClientObservation(
        count=1,
        ids=[str(record.file_id)],
        note=f"files.get({file_id}); id read from dataFile",
    )


def _build_battery(base_url: str | None = None) -> ApiBattery:
    """Build the Dataverse conformance battery for ``base_url``."""
    resolved = (base_url if base_url is not None else _base_url()).rstrip("/")
    search_url = f"{resolved}/search"
    return ApiBattery(
        api="dataverse",
        error_convention=ErrorConvention.HTTP_STATUS,
        count=_count,
        ids=_ids,
        native_error=_native_error,
        echoed_page_size=_echoed_page_size,
        has_next_link=_has_next_link,
        auth=_auth,
        min_interval=1.0,
        # Dataverse metadata terms vary per dataset; not CC0.
        license_allows_excerpt=False,
        cases=[
            BatteryCase(
                probe=Probe.P1,
                request=Req(
                    url=search_url,
                    params={"q": QUERY, "type": "bogus", "per_page": "1"},
                ),
                baselines={
                    "unfiltered": Req(
                        url=search_url, params={"q": QUERY, "per_page": "1"}
                    )
                },
                client_call=_p1_client,
                expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
                notes="Invalid enum value for the typed type filter.",
            ),
            BatteryCase(
                probe=Probe.P2,
                request=Req(
                    url=search_url,
                    params={"q": QUERY, "typ": "dataset", "per_page": "1"},
                ),
                baselines={
                    "unfiltered": Req(
                        url=search_url, params={"q": QUERY, "per_page": "1"}
                    ),
                    "filtered": Req(
                        url=search_url,
                        params={"q": QUERY, "type": "dataset", "per_page": "1"},
                    ),
                },
                client_call=_p2_client,
                expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
                notes="Misspelled type key passed through the client's extra params.",
            ),
            BatteryCase(
                probe=Probe.P3,
                request=Req(url=search_url, params={"q": QUERY, "per_page": "10000"}),
                requested_size=10000,
                documented_max=DOCUMENTED_PER_PAGE_MAX,
                client_call=_p3_client,
                expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
                notes="per_page=10000 is 10x the documented cap of 1000.",
            ),
            BatteryCase(
                probe=Probe.P4,
                request=Req(url=search_url),
                na_reason="No documented offset window on the search route.",
            ),
            BatteryCase(
                probe=Probe.P5,
                request=Req(url=f"{resolved}/files/{MISSING_FILE_ID}"),
                client_call=_p5_client,
                expected_client_outcome=ClientOutcome.CLIENT_RAISED,
                notes="Numeric file id that does not exist on the host (checked live).",
            ),
            BatteryCase(
                probe=Probe.P6,
                request=Req(url=search_url, params={"q": QUERY, "per_page": "1"}),
                notes="Descriptive: quota headers on an ordinary 200.",
            ),
        ],
    )


BATTERY = _build_battery(BASE_URL)


TARGETED = [
    TargetedProbe(
        probe_id="dataverse.file-id-nesting",
        api="dataverse",
        item_ids=["dataverse-12"],
        description="A file metadata record nests the numeric id under dataFile.id.",
        expected_upstream_defect=(
            "The /files/{id} answer carries no top-level id; the numeric id "
            "sits one level down under dataFile.id."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
        raw=_file_id_nesting_raw,
        client=_file_id_nesting_client,
    ),
]
