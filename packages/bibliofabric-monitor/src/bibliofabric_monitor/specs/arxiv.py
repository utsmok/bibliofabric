"""The arXiv conformance battery and targeted probes.

The battery runs on the Atom API (``export.arxiv.org/api/query``), the route
a harvest uses. Per the study's convention assignment, the Atom route counts
as HTTP_STATUS: the API answers malformed requests with 4xx statuses. The
OAI-PMH endpoint on ``oaipmh.arxiv.org`` is not probed here; the battery is
one route family per API and no codebook item targets OAI.
"""

import xml.etree.ElementTree as ET
from collections.abc import Mapping

from bibliofabric.arxiv import ArxivClient, ArxivEntry, ArxivSettings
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

BASE_URL = "https://export.arxiv.org/api"
QUERY = f"{BASE_URL}/query"

#: The documentation caps one slice at 2000 results.
DOCUMENTED_PER_PAGE_MAX = 2000
#: start + max_results may not pass 30000, the documented reach of one query.
DOCUMENTED_WINDOW = 30_000

#: A query whose result set is in the millions, so every slice size below is
#: smaller than its total.
SEARCH = "all:electron"

_ATOM = "http://www.w3.org/2005/Atom"
_OPENSEARCH = "http://a9.com/-/spec/opensearch/1.1/"

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200
#: Status returned by arXiv's deterministic Atom error feed on max_results=0.
HTTP_INTERNAL_SERVER_ERROR = 500

#: Entry ID prefixes that identify an arXiv Atom API error feed.
_ERROR_ID_PREFIXES = (
    "http://arxiv.org/api/errors",
    "https://arxiv.org/api/errors",
)

#: Well-formed new-style arXiv id that does not exist (confirmed live before
#: the run: the id_list answer carries totalResults 0).
MISSING_ID = "9999.99999"


def _entries(response: RecordedResponse) -> list[ET.Element]:
    """Parse the Atom feed and return its entry elements."""
    try:
        root = ET.fromstring(response.text())
    except ET.ParseError:
        return []
    return root.findall(f"{{{_ATOM}}}entry")


def _is_atom_error_feed(response: RecordedResponse) -> bool:
    """Return True when the body is an Atom feed carrying an arXiv error entry."""
    try:
        root = ET.fromstring(response.text())
    except ET.ParseError:
        return False
    if root.tag != f"{{{_ATOM}}}feed":
        return False
    for entry in root.findall(f"{{{_ATOM}}}entry"):
        element = entry.find(f"{{{_ATOM}}}id")
        if (
            element is not None
            and element.text
            and element.text.strip().startswith(_ERROR_ID_PREFIXES)
        ):
            return True
    return False


def _int_text(root: ET.Element, tag: str) -> int | None:
    element = root.find(f"{{{_OPENSEARCH}}}{tag}")
    if element is None or element.text is None:
        return None
    try:
        return int(element.text.strip())
    except ValueError:
        return None


def _count(response: RecordedResponse) -> int | None:
    try:
        root = ET.fromstring(response.text())
    except ET.ParseError:
        return None
    return _int_text(root, "totalResults")


def _ids(response: RecordedResponse) -> list[str]:
    ids = []
    for entry in _entries(response):
        element = entry.find(f"{{{_ATOM}}}id")
        if element is not None and element.text:
            ids.append(element.text.strip().rsplit("/abs/", 1)[-1])
    return ids


def _native_error(response: RecordedResponse) -> None:
    """The Atom route reports errors by status (a 4xx error feed)."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    try:
        root = ET.fromstring(response.text())
    except ET.ParseError:
        return None
    return _int_text(root, "itemsPerPage")


def _has_next_link(response: RecordedResponse) -> bool:
    try:
        root = ET.fromstring(response.text())
    except ET.ParseError:
        return False
    for element in root.findall(f"{{{_ATOM}}}link"):
        if element.get("rel") == "next":
            return True
    return False


def _client(credentials: Mapping[str, str]) -> ArxivClient:
    """Build an ArxivClient from the host credentials (none are needed)."""
    return ArxivClient(ArxivSettings(_env_file=None))


async def _page_observation(note: str, page: Page[ArxivEntry]) -> ClientObservation:
    total = page.total
    ids = [str(entry.id) for entry in page.results]
    return ClientObservation(
        count=total if isinstance(total, int) else len(ids),
        returned_count=len(page.results),
        ids=ids,
        note=note,
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client rejects a page_size above the documented 2000."""
    async with _client(context.credentials) as client:
        page = await client.query.search(query=SEARCH, page_size=20000)
    return await _page_observation("query.search(page_size=20000)", page)


async def _p4_client(context: ProbeContext) -> ClientObservation:
    """The client rejects an offset past the documented 30000 reach."""
    async with _client(context.credentials) as client:
        page = await client.query.search(query=SEARCH, offset=30000, page_size=5)
    return await _page_observation("query.search(offset=30000)", page)


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """The client maps an unknown id to NotFoundError."""
    async with _client(context.credentials) as client:
        entry = await client.query.get(MISSING_ID)
    return ClientObservation(count=1, ids=[str(entry.id)], note="query.get(missing)")


async def _max_results_zero_raw(context: ProbeContext) -> Observation:
    """Bare probe of max_results=0 failing with an Atom error feed or one entry (arxiv-06)."""
    outcome = await context.client.send(
        "arxiv.max-results-zero.raw",
        Req(
            url=QUERY, params={"search_query": SEARCH, "start": "0", "max_results": "0"}
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    if status == HTTP_INTERNAL_SERVER_ERROR:
        if _is_atom_error_feed(outcome.response):
            return Observation(
                reproduced=True,
                details={"status": status, "atom_error_feed": True},
            )
        return Observation(
            reproduced=None,
            details={"status": status, "atom_error_feed": False},
        )
    if status != HTTP_OK:
        return Observation(reproduced=None, details={"status": status})
    entries = len(_entries(outcome.response))
    return Observation(
        reproduced=entries == 1,
        details={"count": entries, "total_results": _count(outcome.response)},
    )


async def _max_results_zero_client(context: ProbeContext) -> ClientObservation:
    """The client rejects page_size=0 before any request."""
    async with _client(context.credentials) as client:
        page = await client.query.search(query=SEARCH, page_size=0)
    return await _page_observation("query.search(page_size=0)", page)


BATTERY = ApiBattery(
    api="arxiv",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    # The arXiv terms of use ask for one request every three seconds.
    min_interval=3.0,
    # arXiv metadata is not CC0.
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=QUERY,
                params={
                    "search_query": SEARCH,
                    "start": "0",
                    "max_results": "5",
                    "sortBy": "bogus",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=QUERY,
                    params={"search_query": SEARCH, "start": "0", "max_results": "5"},
                )
            },
            client_call=None,
            notes="Invalid enum value for the typed sortBy parameter; the client validates sorts before sending.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=QUERY,
                params={
                    "search_query": SEARCH,
                    "start": "0",
                    "max_results": "5",
                    "sortByy": "submittedDate",
                    "sortOrder": "descending",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=QUERY,
                    params={"search_query": SEARCH, "start": "0", "max_results": "5"},
                ),
                "filtered": Req(
                    url=QUERY,
                    params={
                        "search_query": SEARCH,
                        "start": "0",
                        "max_results": "5",
                        "sortBy": "submittedDate",
                        "sortOrder": "descending",
                    },
                ),
            },
            client_call=None,
            notes="Misspelled sortBy key; sorting does not change the reported total.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=QUERY,
                params={"search_query": SEARCH, "start": "0", "max_results": "20000"},
            ),
            requested_size=20000,
            documented_max=DOCUMENTED_PER_PAGE_MAX,
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            expected_status=500,
            notes="max_results=20000 is 10x the documented 2000 per slice; "
            "the Atom API answers 500 after retry on the oversized slice "
            "(stable in every stored run since 2026-12-11), so the case "
            "records 500 as the expected status. A 200 answer would surface "
            "as an outcome change and show the real clamp behavior.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=QUERY,
                params={"search_query": SEARCH, "start": "30000", "max_results": "5"},
            ),
            baselines={
                "first_page": Req(
                    url=QUERY,
                    params={"search_query": SEARCH, "start": "0", "max_results": "5"},
                ),
                "last_in_window_page": Req(
                    url=QUERY,
                    params={
                        "search_query": SEARCH,
                        "start": "29995",
                        "max_results": "5",
                    },
                ),
            },
            window=DOCUMENTED_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            expected_status=500,
            notes="Offset 30000 is the documented reach of one query. The "
            "Atom API answers 500 after retry on the past-window page "
            "(stable in every stored run since 2026-12-11), so the case "
            "records 500 as the expected status.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=QUERY, params={"id_list": MISSING_ID}),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Well-formed arXiv id that does not exist (checked live).",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=QUERY,
                params={"search_query": SEARCH, "start": "0", "max_results": "1"},
            ),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="arxiv.max-results-zero",
        api="arxiv",
        item_ids=["arxiv-06"],
        description=(
            "max_results=0 answers HTTP 500 with an Atom error feed "
            "(or HTTP 200 with one entry) rather than an empty slice."
        ),
        expected_upstream_defect=(
            "An empty slice request answers HTTP 500 with an Atom error feed "
            "(https://arxiv.org/api/errors) or HTTP 200 with one Atom entry "
            "instead of returning zero entries."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
        raw=_max_results_zero_raw,
        client=_max_results_zero_client,
    ),
]
