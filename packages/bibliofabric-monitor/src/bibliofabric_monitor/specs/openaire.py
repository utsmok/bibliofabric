"""The OpenAIRE Graph and Scholexplorer conformance battery and probes.

The battery runs on the Graph V4 search routes (``/graph/v4/...``); the
targeted probes cover the Scholexplorer Links routes on
``api.scholexplorer.openaire.eu`` and the V4 facet and datasources routes.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.openaire import OpenAireClient
from bibliofabric.openaire.config import OpenAireSettings
from bibliofabric.openaire.filters import DataSourcesFilters, ResearchProductsFilters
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

GRAPH_URL = "https://api.openaire.eu/graph"
V4_PRODUCTS = f"{GRAPH_URL}/v4/research-products"
V4_DATASOURCES = f"{GRAPH_URL}/v4/datasources"
SCHOLIX_URL = "https://api.scholexplorer.openaire.eu"

#: Ordinary-success status and loud validation status codes.
HTTP_OK = 200
_LOUD_REJECTION_STATUSES = frozenset({400, 422})

#: The documented V4 maximum page size; larger values answer 400.
DOCUMENTED_PAGE_SIZE_MAX = 100
#: The documented offset-paging window (offset <= 10,000).
OFFSET_WINDOW = 10_000

#: A real link provider name, used for the linkProvider filter probe.
LINK_PROVIDER = "OpenCitations"

#: The walk the unpinned-window probe repeats: pages of the targetType query.
UNPINNED_PAGE_SIZE = 25
UNPINNED_PAGES = 2


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:  # noqa: ARG001
    """The Graph API is open; the anonymous quota is per IP."""
    return None


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _header(response: RecordedResponse) -> dict[str, Any]:
    header = _body(response).get("header")
    return header if isinstance(header, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    value = _header(response).get("numFound")
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    results = _body(response).get("results", [])
    return [str(r.get("id")) for r in results if isinstance(r, dict) and r.get("id")]


def _native_error(response: RecordedResponse) -> None:  # noqa: RET501 - extractor contract needs a callable
    """Graph routes report errors by status (400/404/500 JSON bodies)."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    value = _header(response).get("pageSize")
    return value if isinstance(value, int) else None


def _has_next_link(response: RecordedResponse) -> bool:  # noqa: ARG001
    return False


def _client(credentials: Mapping[str, str]) -> OpenAireClient:
    return OpenAireClient(
        OpenAireSettings(_env_file=None),
        client_id=credentials.get("OPENAIRE_CLIENT_ID") or None,
        client_secret=credentials.get("OPENAIRE_CLIENT_SECRET") or None,
    )


async def _products_page(
    context: ProbeContext, note: str, **kwargs: Any
) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.research_products.search(**kwargs)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(r.id) for r in page.results[:10] if r.id],
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    filters = ResearchProductsFilters(from_publication_date="notadate")
    return await _products_page(
        context,
        "research_products.search(query='quantum', filters=from_publication_date='notadate')",
        query="quantum",
        filters=filters,
        page_size=1,
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    params = {"search": "quantum", "fromPublicationDat": "2020-01-01", "page_size": "1"}
    async with _client(context.credentials) as client:
        await client.request("GET", "v4/research-products", params=params)
    return ClientObservation(count=None, note="GET v4 with misspelt fromPublicationDat")


async def _p3_client(context: ProbeContext) -> ClientObservation:
    return await _products_page(
        context,
        "research_products.search(query='quantum', page_size=1000)",
        query="quantum",
        page_size=1000,
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    return await _products_page(
        context,
        "research_products.search(query='quantum', page=501, page_size=20)",
        query="quantum",
        page=501,
        page_size=20,
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        product = await client.research_products.get(
            "publication::zzzznonexistent000000"
        )
    return ClientObservation(
        count=1, ids=[str(product.id)], note="get(missing internal id)"
    )


async def _scholix_total(
    context: ProbeContext, ref: str, params: dict[str, str]
) -> tuple[int | None, int | None]:
    """Send one Scholix Links request; return (totalLinks, rows)."""
    outcome = await context.client.send(
        ref, Req(url=f"{SCHOLIX_URL}/v3/Links", params=params)
    )
    if (
        outcome.problem is not None
        or outcome.response is None
        or outcome.response.status_code != HTTP_OK
    ):
        return None, None
    try:
        body = outcome.response.json()
    except ValueError:
        return None, None
    total = body.get("totalLinks")
    rows = body.get("result") or []
    return (
        total if isinstance(total, int) else None,
        len(rows) if isinstance(rows, list) else None,
    )


async def _link_provider_raw(context: ProbeContext) -> Observation:
    details: dict[str, Any] = {}
    totals: dict[str, int | None] = {}
    cases = (
        ("plain", {"targetType": "publication", "page": "0", "size": "1"}),
        (
            "provider",
            {
                "targetType": "publication",
                "linkProvider": LINK_PROVIDER,
                "page": "0",
                "size": "1",
            },
        ),
    )
    for label, params in cases:
        total, _rows = await _scholix_total(
            context, f"openaire.scholix-v3-linkprovider.raw.{label}", params
        )
        totals[label] = total
    plain_total = totals.get("plain")
    provider_total = totals.get("provider")
    if not isinstance(plain_total, int) or not isinstance(provider_total, int):
        return Observation(reproduced=None, details={**details, "totalLinks": totals})
    return Observation(
        reproduced=bool(provider_total == plain_total and plain_total > 0),
        details={**details, "totalLinks": totals, "count": provider_total},
    )


async def _link_provider_client(context: ProbeContext) -> ClientObservation:
    filters = {"link_provider": LINK_PROVIDER}
    async with _client(context.credentials) as client:
        page = await client.scholix.search(filters, page_size=1)
    return ClientObservation(count=page.total, note="scholix.search(link_provider=...)")


async def _scholix_dates_raw(context: ProbeContext) -> Observation:
    details: dict[str, Any] = {}
    total, _rows = await _scholix_total(
        context,
        "openaire.scholix-v3-dates-zero.raw",
        {
            "targetType": "publication",
            "from": "2020-01-01",
            "to": "2020-12-31",
            "page": "0",
            "size": "1",
        },
    )
    details["totalLinks_with_dates"] = total
    details["count"] = total
    return Observation(
        reproduced=(total == 0) if total is not None else None,
        details=details,
    )


async def _scholix_v2_dates_raw(context: ProbeContext) -> Observation:
    details: dict[str, Any] = {}
    totals: dict[str, int | None] = {}
    cases = (
        ("plain", {"sourceType": "publication", "page": "0", "size": "1"}),
        (
            "dates",
            {
                "sourceType": "publication",
                "from": "2020-01-01",
                "to": "2020-12-31",
                "page": "0",
                "size": "1",
            },
        ),
    )
    for label, params in cases:
        outcome = await context.client.send(
            f"openaire.scholix-v2-dates.raw.{label}",
            Req(url=f"{SCHOLIX_URL}/v2/Links", params=params),
        )
        if (
            outcome.problem is not None
            or outcome.response is None
            or outcome.response.status_code != HTTP_OK
        ):
            details["problem"] = outcome.problem or (
                f"http_{outcome.response.status_code}"
                if outcome.response is not None
                else "transport_error"
            )
            return Observation(reproduced=None, details=details)
        try:
            body = outcome.response.json()
        except ValueError:
            return Observation(reproduced=None, details={"problem": "invalid_json"})
        total = body.get("totalLinks")
        totals[label] = total if isinstance(total, int) else None
    if totals.get("plain") is None or totals.get("dates") is None:
        return Observation(reproduced=None, details={**details, "totalLinks": totals})
    return Observation(
        reproduced=bool(totals["plain"] == totals["dates"]),
        details={**details, "totalLinks": totals},
    )


async def _pid_literal_raw(context: ProbeContext) -> Observation:
    details: dict[str, Any] = {}
    totals: dict[str, int | None] = {}
    cases = (
        ("url", "https://doi.org/10.1038/nature12373"),
        ("bare", "10.1038/nature12373"),
    )
    for label, pid in cases:
        total, _rows = await _scholix_total(
            context,
            f"openaire.scholix-pid-literal.raw.{label}",
            {"targetPid": pid, "page": "0", "size": "1"},
        )
        totals[label] = total
    url_total = totals.get("url")
    bare_total = totals.get("bare")
    if url_total is None or bare_total is None:
        return Observation(reproduced=None, details={**details, "totalLinks": totals})
    return Observation(
        reproduced=bool(url_total == 0 and bare_total > 0),
        details={**details, "totalLinks": totals},
    )


async def _pid_literal_client(context: ProbeContext) -> ClientObservation:
    filters = {"target_pid": "https://doi.org/10.1038/nature12373"}
    async with _client(context.credentials) as client:
        page = await client.scholix.search(filters, page_size=1)
    return ClientObservation(count=page.total, note="scholix.search(resolver-URL pid)")


def _facet_counts(response: RecordedResponse) -> dict[str, int]:
    try:
        body = response.json()
    except ValueError:
        return {}
    facets = body.get("facets") if isinstance(body, dict) else None
    counts: dict[str, int] = {}
    if not isinstance(facets, dict):
        return counts
    for buckets in facets.values():
        if not isinstance(buckets, dict):
            continue
        for name, count in buckets.items():
            if isinstance(count, bool):
                continue
            if isinstance(count, int):
                counts[str(name)] = count
            elif isinstance(count, str):
                try:
                    counts[str(name)] = int(count)
                except ValueError:
                    continue
    return counts


def _facet_agrees(facet_count: int | None, plain: int | None) -> bool:
    """Two counts from two responses agree within the 0.1 percent rule.

    The facet bucket and the filtered numFound come from two requests, so
    a corpus that re-indexes between them drifts by a few records; the
    battery's tolerance rule absorbs that noise (live drift measured at 2
    in 1.5 million on 2026-12-31).
    """
    if facet_count is None or plain is None:
        return False
    if plain == 0:
        return facet_count == 0
    return abs(facet_count - plain) / plain <= EQUAL_COUNT_TOLERANCE


async def _facet_mismatch_raw(context: ProbeContext) -> Observation:
    details: dict[str, Any] = {}
    facet_outcome = await context.client.send(
        "openaire.graph-facet-mismatch.raw.facets",
        Req(
            url=V4_PRODUCTS,
            params={"search": "quantum", "facets": "type", "page_size": "1"},
        ),
    )
    if (
        facet_outcome.problem is not None
        or facet_outcome.response is None
        or facet_outcome.response.status_code != HTTP_OK
    ):
        details["problem"] = facet_outcome.problem or (
            f"http_{facet_outcome.response.status_code}"
            if facet_outcome.response is not None
            else "transport_error"
        )
        return Observation(reproduced=None, details=details)
    counts = _facet_counts(facet_outcome.response)
    details["facet_counts"] = counts
    details["numFound_faceted"] = _count(facet_outcome.response)
    plain_outcome = await context.client.send(
        "openaire.graph-facet-mismatch.raw.plain_count",
        Req(
            url=V4_PRODUCTS,
            params={
                "search": "quantum",
                "filter": "type:publication",
                "page_size": "1",
            },
        ),
    )
    if (
        plain_outcome.problem is not None
        or plain_outcome.response is None
        or plain_outcome.response.status_code != HTTP_OK
    ):
        details["problem"] = plain_outcome.problem or (
            f"http_{plain_outcome.response.status_code}"
            if plain_outcome.response is not None
            else "transport_error"
        )
        return Observation(reproduced=None, details=details)
    plain = _count(plain_outcome.response)
    details["numFound_type_publication"] = plain
    if plain is None or details["numFound_faceted"] is None:
        details["problem"] = "unreadable_count"
        return Observation(reproduced=None, details=details)
    facet_publication = counts.get("publication")
    agrees = _facet_agrees(facet_publication, plain)
    total = sum(counts.values())
    details["facet_sum"] = total
    details["numFound_sum_disagrees"] = (
        details["numFound_faceted"] is not None and total != details["numFound_faceted"]
    )
    return Observation(
        reproduced=bool(not agrees or details["numFound_sum_disagrees"]),
        details=details,
    )


async def _facet_mismatch_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        facets = await client.research_products.facets("type", query="quantum")
        page = await client.research_products.search(query="quantum", page_size=1)
    type_counts = facets.get("type", {})
    facet_sum = sum(type_counts.values())
    silent = page.total is not None and not _facet_agrees(facet_sum, page.total)
    return ClientObservation(
        count=page.total,
        returned_silent=silent,
        note=f"facets(type) sum={facet_sum} vs numFound={page.total}",
    )


async def _links_walk(
    context: ProbeContext, ref: str
) -> list[tuple[str, str, str]] | None:
    """Fetch the first pages of the targetType query; return ordered triples.

    Returns None when a page fails (transport error, non-200 status, or an
    unparseable body), because a partial walk cannot support a verdict.
    """
    triples: list[tuple[str, str, str]] = []
    for page in range(UNPINNED_PAGES):
        outcome = await context.client.send(
            ref,
            Req(
                url=f"{SCHOLIX_URL}/v3/Links",
                params={
                    "targetType": "publication",
                    "page": str(page),
                    "size": str(UNPINNED_PAGE_SIZE),
                },
            ),
        )
        if outcome.response is None:
            return None
        if outcome.response.status_code != HTTP_OK:
            return None
        try:
            rows = outcome.response.json().get("result") or []
        except ValueError:
            return None
        for row in rows:
            if not isinstance(row, dict):
                continue
            source = str(row.get("Source") or {})
            target = str(row.get("Target") or {})
            triples.append((source, target, str(row.get("LinkPublicationDate"))))
    return triples


async def _unpinned_raw(context: ProbeContext) -> Observation:
    """Two walks over the same pages; differences show the window is unpinned."""
    first = await _links_walk(context, "openaire.links-window-unpinned.raw.walk1")
    second = await _links_walk(context, "openaire.links-window-unpinned.raw.walk2")
    if first is None or second is None:
        return Observation(reproduced=None, details={"problem": "walk_failed"})
    if not first or not second:
        return Observation(reproduced=None, details={"problem": "empty_walk"})
    return Observation(
        reproduced=bool(first != second),
        details={
            "walk1_rows": len(first),
            "walk2_rows": len(second),
            "identical": first == second,
        },
    )


async def _funder_filter_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "openaire.graph-funder-filter.raw",
        Req(
            url=V4_PRODUCTS,
            params={
                "search": "quantum",
                "filter": "projects.funder:EC",
                "page_size": "1",
            },
        ),
    )
    if outcome.problem is not None or outcome.response is None:
        return Observation(
            reproduced=None,
            details={"problem": outcome.problem or "transport_error"},
        )
    status = outcome.response.status_code
    if status in _LOUD_REJECTION_STATUSES:
        return Observation(reproduced=False, details={"status": status})
    if status != HTTP_OK:
        return Observation(reproduced=None, details={"status": status})
    try:
        message = outcome.response.json().get("message")
    except ValueError:
        message = None
    count = _count(outcome.response)
    if count is None:
        return Observation(
            reproduced=None,
            details={
                "status": status,
                "message": message,
                "problem": "unreadable_count",
            },
        )
    reproduced = message is None and count == 0
    return Observation(
        reproduced=reproduced,
        details={"status": status, "message": message, "count": count},
    )


async def _funder_filter_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.research_products.search(
            query="quantum", params={"filter": "projects.funder:EC"}, page_size=1
        )
    return ClientObservation(
        count=page.total,
        returned_silent=page.total == 0,
        note="search(params={'filter': 'projects.funder:EC'})",
    )


async def _datasources_type_raw(context: ProbeContext) -> Observation:
    details: dict[str, Any] = {}
    filtered_outcome = await context.client.send(
        "openaire.datasources-type-filter.raw.filtered",
        Req(
            url=V4_DATASOURCES,
            params={"filter": "type:pubsrepository::journal", "page_size": "1"},
        ),
    )
    if filtered_outcome.problem is not None or filtered_outcome.response is None:
        details["problem"] = filtered_outcome.problem or "transport_error"
        return Observation(reproduced=None, details=details)
    details["status_filtered"] = filtered_outcome.response.status_code
    filtered_count = _count(filtered_outcome.response)
    details["numFound_filtered"] = filtered_count
    details["count"] = filtered_count
    plain_outcome = await context.client.send(
        "openaire.datasources-type-filter.raw.plain",
        Req(url=V4_DATASOURCES, params={"page_size": "1"}),
    )
    if plain_outcome.problem is not None or plain_outcome.response is None:
        details["problem"] = plain_outcome.problem or "transport_error"
        return Observation(reproduced=None, details=details)
    details["status_plain"] = plain_outcome.response.status_code
    plain_count = _count(plain_outcome.response)
    details["numFound_plain"] = plain_count
    if (
        filtered_outcome.response.status_code != HTTP_OK
        or plain_outcome.response.status_code != HTTP_OK
        or filtered_count is None
        or plain_count is None
    ):
        return Observation(reproduced=None, details=details)
    return Observation(
        reproduced=bool(filtered_count == 0 and plain_count > 0),
        details=details,
    )


async def _datasources_type_client(context: ProbeContext) -> ClientObservation:
    filters = DataSourcesFilters(type="pubsrepository::journal")
    async with _client(context.credentials) as client:
        page = await client.data_sources.search(filters, page_size=1)
    return ClientObservation(count=page.total, note="datasources search(type=...)")


BATTERY = ApiBattery(
    api="openaire",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=_auth,
    min_interval=1.0,
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=V4_PRODUCTS,
                params={
                    "search": "quantum",
                    "fromPublicationDate": "notadate",
                    "page_size": "1",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=V4_PRODUCTS, params={"search": "quantum", "page_size": "1"}
                )
            },
            client_call=_p1_client,
            notes="Invalid value for a typed date filter; live V4 answers 200 with "
            "the unfiltered count (the V3 route answered 500).",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=V4_PRODUCTS,
                params={
                    "search": "quantum",
                    "fromPublicationDat": "2020-01-01",
                    "page_size": "1",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=V4_PRODUCTS, params={"search": "quantum", "page_size": "1"}
                ),
                "filtered": Req(
                    url=V4_PRODUCTS,
                    params={
                        "search": "quantum",
                        "fromPublicationDate": "2020-01-01",
                        "page_size": "1",
                    },
                ),
            },
            client_call=_p2_client,
            notes="Typo of a real parameter key; the V4 route ignores unknown "
            "parameters (the V3 route rejected them with 400).",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=V4_PRODUCTS, params={"search": "quantum", "page_size": "1000"}
            ),
            requested_size=1000,
            documented_max=DOCUMENTED_PAGE_SIZE_MAX,
            client_call=_p3_client,
            notes="Ten times the documented page_size maximum; live answers 400 "
            "page_size must be between 1 and 100.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=V4_PRODUCTS,
                params={"search": "quantum", "page": "501", "page_size": "20"},
            ),
            baselines={
                "first_page": Req(
                    url=V4_PRODUCTS,
                    params={"search": "quantum", "page": "1", "page_size": "20"},
                ),
                "last_in_window_page": Req(
                    url=V4_PRODUCTS,
                    params={"search": "quantum", "page": "500", "page_size": "20"},
                ),
            },
            requested_size=20,
            documented_max=20,
            window=OFFSET_WINDOW,
            client_call=_p4_client,
            notes="Page 501 puts offset 10,000 at the documented offset window edge.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=f"{GRAPH_URL}/v3/research-products/publication::zzzznonexistent000000"
            ),
            client_call=_p5_client,
            notes="Syntactically valid internal id that does not exist, on the V3 "
            "by-id route (V4 has none); raw colons, as the route requires.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=V4_PRODUCTS, params={"search": "quantum", "page_size": "1"}
            ),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="openaire.scholix-v3-linkprovider-ignored",
        api="openaire",
        item_ids=["openaire-04"],
        description=(
            "/v3/Links does not declare linkProvider and silently ignores it, while "
            "/v2/Links filters by it properly."
        ),
        expected_upstream_defect=(
            "Adding linkProvider to a v3 query answers the same totalLinks as the "
            "query without it."
        ),
        raw=_link_provider_raw,
        client=_link_provider_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="openaire.scholix-v3-dates-zero",
        api="openaire",
        item_ids=["openaire-05"],
        description=(
            "/v3/Links accepts from and to but returns zero rows for every tested "
            "date value."
        ),
        expected_upstream_defect=(
            "The dated v3 query answers totalLinks 0 with HTTP 200 while the same "
            "query without dates answers rows."
        ),
        raw=_scholix_dates_raw,
        client=None,
        repeats=1,
    ),
    TargetedProbe(
        probe_id="openaire.scholix-v2-dates-ignored",
        api="openaire",
        item_ids=["openaire-06"],
        description=(
            "/v2/Links has no from/to parameters and silently ignores them, "
            "returning unfiltered links."
        ),
        expected_upstream_defect=(
            "The dated v2 query answers the same totalLinks as the query without "
            "dates, so the requested window never narrows anything."
        ),
        raw=_scholix_v2_dates_raw,
        client=None,
        repeats=1,
    ),
    TargetedProbe(
        probe_id="openaire.scholix-pid-literal",
        api="openaire",
        item_ids=["openaire-07"],
        description=(
            "Scholexplorer compares sourcePid and targetPid as literal strings: a "
            "DOI resolver URL or a doi: prefix matches nothing while the bare DOI "
            "matches."
        ),
        expected_upstream_defect=(
            "targetPid=https://doi.org/10.1038/nature12373 answers totalLinks 0 "
            "while targetPid=10.1038/nature12373 answers rows."
        ),
        raw=_pid_literal_raw,
        client=_pid_literal_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="openaire.graph-facet-mismatch",
        api="openaire",
        item_ids=["openaire-08"],
        description=(
            "V4 facet counts come from different aggregation paths than the header "
            "numFound and can disagree with a plain search for the same value. Live "
            "on 2026-12-31 the type facets match both the filtered numFound and the "
            "plain total within re-indexing noise, and the API docs state facet "
            "counts always reflect the filtered result set, so the coded claim did "
            "not reproduce."
        ),
        expected_upstream_defect=None,
        raw=_facet_mismatch_raw,
        client=_facet_mismatch_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="openaire.links-window-unpinned",
        api="openaire",
        item_ids=["openaire-10"],
        description=(
            "The links route has no cursor or sort, so its page window is not pinned: "
            "ordering shifts between requests can skip or duplicate relations."
        ),
        expected_upstream_defect=(
            "Two walks over the same v3 Links pages return different ordered "
            "(source, target, date) triples."
        ),
        raw=_unpinned_raw,
        client=None,
        repeats=3,
    ),
    TargetedProbe(
        probe_id="openaire.graph-funder-filter-zero",
        api="openaire",
        item_ids=["openaire-13"],
        description=(
            "filter=projects.funder:EC answers HTTP 200 with zero rows for a "
            "quantum search whose unfiltered hits number 2.1M, while "
            "filter=links.funding.funder.shortname:EC matches 71,011 of them "
            "(checked 2026-12-09, after the V4 filter rename)."
        ),
        expected_upstream_defect=(
            "The plausible funder filter silently empties the result set with HTTP 200."
        ),
        raw=_funder_filter_raw,
        client=_funder_filter_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="openaire.datasources-type-filter-zero",
        api="openaire",
        item_ids=["openaire-14"],
        description=(
            "The V4 datasources type and jurisdiction filters return zero rows for "
            "queries whose unfiltered hits carry exactly those values."
        ),
        expected_upstream_defect=(
            "filter=type:pubsrepository::journal answers numFound 0 while the "
            "unfiltered datasources search is positive."
        ),
        raw=_datasources_type_raw,
        client=_datasources_type_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
]
