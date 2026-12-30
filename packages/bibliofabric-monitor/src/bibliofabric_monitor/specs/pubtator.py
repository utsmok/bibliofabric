"""The NCBI PubTator 3 conformance battery and targeted probes.

The battery runs on ``/search/`` (P1 to P4 and P6) and
``/publications/export/biocjson`` (P5). PubTator 3 signals errors with HTTP
statuses (including HTTP 400 when an exported PMID has no annotations), so
the convention is HTTP_STATUS. Upstream documents a 3 requests/second limit
and sends no rate-limit headers; the monitor paces at 2 req/s
(``min_interval=0.5``). Abstracts carry publisher copyrights, so body
excerpts stay off.
"""

from collections.abc import Mapping

from bibliofabric.pubtator import PubtatorClient, PubtatorSettings
from bibliofabric.pubtator.dialect import PUBTATOR_API_BASE_URL, SEARCH_PAGE_SIZE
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
    status_unobserved,
)
from bibliofabric_monitor.transport import RecordedResponse

SEARCH_URL = f"{PUBTATOR_API_BASE_URL}/search/"
SEARCH_NO_SLASH_URL = f"{PUBTATOR_API_BASE_URL}/search"
EXPORT_URL = f"{PUBTATOR_API_BASE_URL}/publications/export/biocjson"
RELATIONS_WITH_SLASH_URL = f"{PUBTATOR_API_BASE_URL}/relations/"

#: Broad query whose total comfortably exceeds any probe page.
BROAD_QUERY = "cancer"
#: Known annotated PubMed ID in PubTator 3.
KNOWN_PMID = "25359968"
#: Syntactically valid PMID with no annotations in PubTator 3.
MISSING_PMID = "999999999"
#: Deep page window for P4.
SEARCH_WINDOW = 10_000

HTTP_OK = 200
HTTP_MOVED_PERMANENTLY = 301
HTTP_BAD_REQUEST = 400
HTTP_NOT_FOUND = 404


def _json(response: RecordedResponse) -> object:
    try:
        return response.json()
    except ValueError:
        return None


def _count(response: RecordedResponse) -> int | None:
    body = _json(response)
    if not isinstance(body, dict):
        return None
    count = body.get("count")
    if isinstance(count, int):
        return count
    docs = body.get("PubTator3")
    if isinstance(docs, list):
        return len(docs)
    return None


def _ids(response: RecordedResponse) -> list[str]:
    body = _json(response)
    if not isinstance(body, dict):
        return []
    results = body.get("results")
    if not isinstance(results, list):
        return []
    ids: list[str] = []
    for item in results:
        if isinstance(item, dict):
            value = item.get("pmid") or item.get("_id")
            if value is not None:
                ids.append(str(value))
    return ids


def _native_error(response: RecordedResponse) -> str | None:
    """PubTator 3 reports errors via HTTP status."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    body = _json(response)
    if isinstance(body, dict) and isinstance(body.get("page_size"), int):
        return body["page_size"]
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    body = _json(response)
    if not isinstance(body, dict):
        return False
    current = body.get("current")
    total_pages = body.get("total_pages")
    return (
        isinstance(current, int)
        and isinstance(total_pages, int)
        and current < total_pages
    )


def _client(credentials: Mapping[str, str]) -> PubtatorClient:
    """Build a PubtatorClient from host credentials (none needed)."""
    return PubtatorClient(
        PubtatorSettings(_env_file=None, mailto=credentials.get("MONITOR_MAILTO")),
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The dialect fixes page_size at 10, so passing page_size raises locally."""
    async with _client(context.credentials) as client:
        page = await client.documents.search(query=BROAD_QUERY, page_size=100)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(doc.pmid or doc.id) for doc in page.results],
        note="documents.search(page_size=100); raises ConfigurationError locally",
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """export.get converts upstream's 400 on an unknown PMID to NotFoundError."""
    async with _client(context.credentials) as client:
        doc = await client.export.get(MISSING_PMID)
    return ClientObservation(
        count=1,
        ids=[str(doc.id)] if doc.id is not None else [],
        note=f"export.get({MISSING_PMID!r})",
    )


async def _pmcids_without_pmids_raw(context: ProbeContext) -> Observation:
    """Export with pmcids only answers HTTP 400 despite API docs listing it."""
    outcome = await context.client.send(
        "pubtator.pmcids-without-pmids-400.raw",
        Req(url=EXPORT_URL, params={"pmcids": "PMC4485557"}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    if status_unobserved(status):
        return Observation(reproduced=None, details={"status": status})
    return Observation(
        reproduced=status == HTTP_BAD_REQUEST,
        details={"status": status},
    )


async def _unknown_pmid_kills_batch_raw(context: ProbeContext) -> Observation:
    """One unknown PMID in a batch fails the entire export request with 400."""
    outcome = await context.client.send(
        "pubtator.unknown-pmid-kills-batch.raw",
        Req(url=EXPORT_URL, params={"pmids": f"{KNOWN_PMID},{MISSING_PMID}"}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    if status_unobserved(status):
        return Observation(reproduced=None, details={"status": status})
    return Observation(
        reproduced=status == HTTP_BAD_REQUEST,
        details={"status": status},
    )


async def _unknown_pmid_kills_batch_client(context: ProbeContext) -> ClientObservation:
    """export.by_ids surfaces APIError when a batch contains an unknown PMID."""
    async with _client(context.credentials) as client:
        docs = await client.export.by_ids([KNOWN_PMID, MISSING_PMID])
    return ClientObservation(
        count=len(docs),
        ids=[str(doc.id) for doc in docs if doc.id is not None],
        note=f"export.by_ids([{KNOWN_PMID!r}, {MISSING_PMID!r}])",
    )


async def _trailing_slash_mismatch_raw(context: ProbeContext) -> Observation:
    """/search without slash 301-redirects while /relations/ with slash 404s."""
    search = await context.client.send(
        "pubtator.trailing-slash-mismatch.search",
        Req(url=SEARCH_NO_SLASH_URL, params={"text": BROAD_QUERY}),
    )
    relations = await context.client.send(
        "pubtator.trailing-slash-mismatch.relations",
        Req(url=RELATIONS_WITH_SLASH_URL, params={"e1": "@GENE_CFTR"}),
    )
    if search.response is None or relations.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    s_status = search.response.status_code
    r_status = relations.response.status_code
    if status_unobserved(s_status) or status_unobserved(r_status):
        return Observation(
            reproduced=None,
            details={"search_status": s_status, "relations_status": r_status},
        )
    return Observation(
        reproduced=(s_status == HTTP_MOVED_PERMANENTLY and r_status == HTTP_NOT_FOUND),
        details={"search_status": s_status, "relations_status": r_status},
    )


BATTERY = ApiBattery(
    api="pubtator",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    # Upstream allows 3 req/s; 2 req/s stays safely under the limit.
    min_interval=0.5,
    license_allows_excerpt=False,
    follow_redirects=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=SEARCH_URL,
                params={"text": BROAD_QUERY, "page": "notanumber"},
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL, params={"text": BROAD_QUERY, "page": "1"}
                )
            },
            notes="Invalid integer for the typed page parameter on /search/.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=SEARCH_URL, params={"txet": BROAD_QUERY}),
            baselines={
                "unfiltered": Req(url=SEARCH_URL),
                "filtered": Req(url=SEARCH_URL, params={"text": BROAD_QUERY}),
            },
            notes="Misspelled text query parameter (txet vs text).",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=SEARCH_URL,
                params={"text": BROAD_QUERY, "page_size": "100"},
            ),
            requested_size=100,
            documented_max=SEARCH_PAGE_SIZE,
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Ten times the fixed page size of 10; upstream ignores "
            "page_size, while the client guards locally with ConfigurationError.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=SEARCH_URL,
                params={"text": BROAD_QUERY, "page": "10001"},
            ),
            baselines={
                "first_page": Req(
                    url=SEARCH_URL, params={"text": BROAD_QUERY, "page": "1"}
                ),
                "last_in_window_page": Req(
                    url=SEARCH_URL, params={"text": BROAD_QUERY, "page": "1000"}
                ),
            },
            window=SEARCH_WINDOW,
            notes="Deep 1-based page number past the 10,000-record window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=EXPORT_URL, params={"pmids": MISSING_PMID}),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Nonexistent PMID on /publications/export/biocjson; upstream "
            "answers HTTP 400 and export.get converts it to NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=SEARCH_URL, params={"text": BROAD_QUERY, "page": "1"}),
            notes="Descriptive: quota headers on an ordinary 200 search.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="pubtator.pmcids-without-pmids-400",
        api="pubtator",
        description="The export route answers HTTP 400 ('pmids is a mandatory "
        "parameter') when given pmcids without pmids, despite docs listing it.",
        expected_upstream_defect=("Callers cannot export PMC articles by PMCID alone."),
        raw=_pmcids_without_pmids_raw,
        client=None,
        expected_client_outcome=None,
    ),
    TargetedProbe(
        probe_id="pubtator.unknown-pmid-kills-batch",
        api="pubtator",
        description="One unknown PMID in a comma-separated export batch causes "
        "the whole request to fail with HTTP 400 rather than skipping the miss.",
        expected_upstream_defect=(
            "A single unannotated PMID aborts the entire batch export with no "
            "per-id error report."
        ),
        raw=_unknown_pmid_kills_batch_raw,
        client=_unknown_pmid_kills_batch_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
    TargetedProbe(
        probe_id="pubtator.trailing-slash-mismatch",
        api="pubtator",
        description="/search without a trailing slash 301-redirects while "
        "/relations/ with a trailing slash answers HTTP 404.",
        expected_upstream_defect=(
            "Inconsistent trailing-slash routing across endpoints breaks "
            "clients that normalize paths uniformly."
        ),
        raw=_trailing_slash_mismatch_raw,
        client=None,
        expected_client_outcome=None,
    ),
]
