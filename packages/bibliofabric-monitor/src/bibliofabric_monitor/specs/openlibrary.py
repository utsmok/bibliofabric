"""The Open Library conformance battery and targeted probes.

The battery runs on ``/search.json`` (P1 to P4 and P6) and on the works
record route (P5). Open Library signals errors by HTTP status, so the
battery runs under HTTP_STATUS. The search answer carries no page-size
echo and no next link, and the count extractor reads the documents on
the page, so a silent page-size clamp shows up as SILENT clamp.
"""

from collections.abc import Mapping

from bibliofabric.openlibrary import OpenLibraryClient, OpenLibrarySettings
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

SEARCH_URL = "https://openlibrary.org/search.json"
WORK_URL = "https://openlibrary.org/works"

#: The client dialect puts the effective page-size cap at 10000; the
#: provider documentation states no numeric maximum.
DOCUMENTED_LIMIT_MAX = 10000

#: The offset window the search dialect records; Open Library documents no
#: numeric result window.
SEARCH_WINDOW = 10000

#: A syntactically valid work OLID that does not exist; confirmed live
#: 2026-12-06: the route answers 404 with a JSON error body.
MISSING_WORK_ID = "OL999999999W"


#: Ordinary-success status for descriptive checks.
HTTP_OK = 200


def _json(response: RecordedResponse) -> object:
    try:
        return response.json()
    except ValueError:
        return None


def _docs(response: RecordedResponse) -> list[dict]:
    body = _json(response)
    if isinstance(body, dict) and isinstance(body.get("docs"), list):
        return [doc for doc in body["docs"] if isinstance(doc, dict)]
    return []


def _count(response: RecordedResponse) -> int | None:
    return len(_docs(response))


def _ids(response: RecordedResponse) -> list[str]:
    return [str(doc["key"]) for doc in _docs(response) if doc.get("key") is not None]


def _native_error(response: RecordedResponse) -> str | None:
    body = _json(response)
    if isinstance(body, dict) and body.get("error") is not None:
        return str(body["error"])
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> OpenLibraryClient:
    """Build an OpenLibraryClient from the host credentials (none needed)."""
    return OpenLibraryClient(
        OpenLibrarySettings(_env_file=None), mailto=credentials.get("MONITOR_MAILTO")
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    """WorkFilters passes extra keys through, so the client sends them too."""
    async with _client(context.credentials) as client:
        page = await client.works.search(
            query="tolkien",
            filters={"has_fulltext": "abc"},
            page_size=1,
        )
    return ClientObservation(
        count=len(page),
        ids=[str(work.key) for work in page],
        note="works.search(filters={has_fulltext: abc})",
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client clamps the page size to the dialect cap before sending."""
    async with _client(context.credentials) as client:
        page = await client.works.search(query="book", page_size=100000)
    return ClientObservation(
        count=len(page),
        note="works.search(page_size=100000)",
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    """The client pages with page; page 211 at limit 50 is offset 10500."""
    async with _client(context.credentials) as client:
        page = await client.works.search(query="book", page=211, page_size=50)
    return ClientObservation(
        count=len(page),
        ids=[str(work.key) for work in page],
        note="works.search(page=211)",
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        work = await client.works.get(MISSING_WORK_ID)
    return ClientObservation(
        count=1, ids=[str(work.key)], note=f"works.get({MISSING_WORK_ID})"
    )


async def _subject_always_200_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "openlibrary.subject-always-200.raw",
        Req(url="https://openlibrary.org/subjects/zzzqqqxxxnotreal.json"),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    body = _json(outcome.response)
    work_count = body.get("work_count") if isinstance(body, dict) else None
    works = body.get("works") if isinstance(body, dict) else None
    return Observation(
        reproduced=status == HTTP_OK and work_count == 0 and works == [],
        details={
            "status": status,
            "count": work_count,
            "work_count": work_count,
            "works_type": type(works).__name__,
        },
    )


async def _subject_always_200_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        subject = await client.subjects.get("zzzqqqxxxnotreal")
    return ClientObservation(
        count=subject.work_count,
        ids=[str(work.key) for work in subject.works],
        note="subjects.get(zzzqqqxxxnotreal)",
    )


async def _ignores_unknown_param_raw(context: ProbeContext) -> Observation:
    clean = await context.client.send(
        "openlibrary.search-ignores-unknown-param.clean",
        Req(url=SEARCH_URL, params={"q": "tolkien", "limit": "1", "fields": "key"}),
    )
    poisoned = await context.client.send(
        "openlibrary.search-ignores-unknown-param.poisoned",
        Req(
            url=SEARCH_URL,
            params={
                "q": "tolkien",
                "limit": "1",
                "fields": "key",
                "bogusunknownparam": "1",
            },
        ),
    )
    if clean.response is None or poisoned.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})

    def _num_found(outcome) -> int | None:
        body = _json(outcome.response)
        value = body.get("numFound") if isinstance(body, dict) else None
        return value if isinstance(value, int) else None

    clean_total = _num_found(clean)
    poisoned_total = _num_found(poisoned)
    return Observation(
        reproduced=(
            clean_total is not None
            and poisoned_total is not None
            and clean_total == poisoned_total
        ),
        details={
            "clean_status": clean.response.status_code,
            "clean_num_found": clean_total,
            "poisoned_status": poisoned.response.status_code,
            "poisoned_num_found": poisoned_total,
            "count": poisoned_total,
        },
    )


async def _ignores_unknown_param_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.works.search(
            query="tolkien",
            filters={"bogusunknownparam": "1"},
            page_size=1,
        )
    return ClientObservation(
        count=page.total,
        ids=[str(work.key) for work in page],
        note="works.search(filters={bogusunknownparam: 1})",
    )


BATTERY = ApiBattery(
    api="openlibrary",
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
                url=SEARCH_URL,
                params={"q": "tolkien", "has_fulltext": "abc", "limit": "1"},
            ),
            baselines={
                "unfiltered": Req(url=SEARCH_URL, params={"q": "tolkien", "limit": "1"})
            },
            notes="has_fulltext is a boolean-typed filter; the search route "
            "ignores invalid values silently.",
            client_call=_p1_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=SEARCH_URL,
                params={"q": "tolkien", "has_fulltextx": "true", "limit": "1"},
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL, params={"q": "tolkien", "limit": "1"}
                ),
                "filtered": Req(
                    url=SEARCH_URL,
                    params={"q": "tolkien", "has_fulltext": "true", "limit": "1"},
                ),
            },
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=SEARCH_URL,
                params={"q": "book", "limit": "100000", "fields": "key"},
            ),
            requested_size=100000,
            documented_max=DOCUMENTED_LIMIT_MAX,
            notes="The provider documentation states no numeric limit cap; "
            "the client dialect and live behavior put the effective cap at "
            "10000 (verified live 2026-12-06). Larger values drop the "
            "connection, which classifies as inconclusive by design.",
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=SEARCH_URL,
                params={"q": "book", "offset": "10500", "limit": "50", "fields": "key"},
            ),
            baselines={
                "first_page": Req(
                    url=SEARCH_URL,
                    params={"q": "book", "offset": "0", "limit": "50", "fields": "key"},
                ),
                "last_in_window_page": Req(
                    url=SEARCH_URL,
                    params={
                        "q": "book",
                        "offset": "9950",
                        "limit": "50",
                        "fields": "key",
                    },
                ),
            },
            window=SEARCH_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="Open Library documents no numeric result window; live on "
            "2026-12-06 the route served offset 10500 normally.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{WORK_URL}/{MISSING_WORK_ID}.json"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes=MISSING_WORK_ID
            + " confirmed nonexistent live on 2026-12-06: the works route "
            "answers 404 with a JSON error body. The subject route that "
            "answers 200 for unknown names is openlibrary-07's targeted "
            "probe.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=SEARCH_URL, params={"q": "tolkien", "limit": "1"}),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="openlibrary.subject-always-200",
        api="openlibrary",
        item_ids=["openlibrary-07"],
        description="The subjects route answers 200 with a valid-looking "
        "Subject (work_count 0, empty works) for an unknown name.",
        expected_upstream_defect="A typo reads as a real subject with no "
        "works instead of an error.",
        raw=_subject_always_200_raw,
        client=_subject_always_200_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="openlibrary.search-ignores-unknown-param",
        api="openlibrary",
        item_ids=["openlibrary-10"],
        description="The search route ignores unknown query parameters, so "
        "a misspelt filter silently returns unfiltered results.",
        expected_upstream_defect="Identical numFound with and without a "
        "bogus parameter.",
        raw=_ignores_unknown_param_raw,
        client=_ignores_unknown_param_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
]
