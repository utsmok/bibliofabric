"""The Figshare conformance battery and targeted probes.

The battery runs on the public article list (``GET /api/v2/articles``), the
route a harvest uses. Figshare reports errors by HTTP status, so the battery
uses HTTP_STATUS. Figshare answers bare JSON arrays and reports no totals,
so the count extractor returns the page length; the P1 and P2 slices use
page_size 500 so a working date filter would change the page length.
"""

from collections.abc import Mapping

from bibliofabric.figshare import (
    ArticlesFilter,
    FigshareArticle,
    FigshareClient,
    FigshareSettings,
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

BASE_URL = "https://api.figshare.com/v2"
ARTICLES = f"{BASE_URL}/articles"

#: The specification documents page_size up to 1000.
DOCUMENTED_PER_PAGE_MAX = 1000
#: The prose documentation caps the offset at 1000; the live wall sits at 5000.
DOCUMENTED_WINDOW = 1000

#: Numeric article id that does not exist (checked live).
MISSING_ARTICLE_ID = "999999999"

#: Slice size that stays under the 1000 cap while exceeding every filtered
#: result count the P1 and P2 probes can produce.
PROBE_PAGE_SIZE = "500"

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200


def _articles(response: RecordedResponse) -> list[dict]:
    body = response.json()
    return (
        [item for item in body if isinstance(item, dict)]
        if isinstance(body, list)
        else []
    )


def _count(response: RecordedResponse) -> int | None:
    body = response.json()
    return len(body) if isinstance(body, list) else None


def _ids(response: RecordedResponse) -> list[str]:
    return [str(item.get("id")) for item in _articles(response) if item.get("id")]


def _native_error(response: RecordedResponse) -> None:
    """Figshare reports errors by status, not in a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    """The x-cursor response header is the only continuation marker."""
    value = response.headers.get("x-cursor")
    return bool(value)


def _client(credentials: Mapping[str, str]) -> FigshareClient:
    """Build a FigshareClient forwarding ``FIGSHARE_API_TOKEN`` when present."""
    return FigshareClient(
        FigshareSettings(_env_file=None),
        api_token=credentials.get("FIGSHARE_API_TOKEN") or None,
    )


async def _page_observation(
    note: str, page: Page[FigshareArticle]
) -> ClientObservation:
    ids = [str(article.id) for article in page.results]
    return ClientObservation(
        count=len(ids), returned_count=len(page.results), ids=ids, note=note
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    """The filter model preserves unknown keys, so the typo travels."""
    async with _client(context.credentials) as client:
        page = await client.articles.latest(
            filters=ArticlesFilter.model_validate({"published_sinc": "2024-01-01"}),
            page_size=500,
        )
    return await _page_observation("articles.latest(published_sinc typo)", page)


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client clamps page_size to the dialect's 1000 before sending."""
    async with _client(context.credentials) as client:
        page = await client.articles.latest(page_size=10000)
    return await _page_observation("articles.latest(page_size=10000)", page)


async def _p4_client(context: ProbeContext) -> ClientObservation:
    """The client rejects an offset past its documented 1000 window."""
    async with _client(context.credentials) as client:
        page = await client.articles.latest(page=56, page_size=20)
    return await _page_observation("articles.latest(page=56, page_size=20)", page)


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """The client maps the 404 of a missing article to NotFoundError."""
    async with _client(context.credentials) as client:
        record = await client.articles.get(MISSING_ARTICLE_ID)
    return ClientObservation(
        count=1, ids=[str(record.id)], note="articles.get(missing)"
    )


async def _unknown_param_raw(context: ProbeContext) -> Observation:
    """Bare probe of ignored unknown query parameters (figshare-06)."""
    plain = await context.client.send(
        "figshare.unknown-param-ignored.plain",
        Req(url=ARTICLES, params={"page_size": "5"}),
    )
    bogus = await context.client.send(
        "figshare.unknown-param-ignored.bogus",
        Req(url=ARTICLES, params={"page_size": "5", "bogus": "1"}),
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


async def _unknown_param_client(context: ProbeContext) -> ClientObservation:
    """The filter model preserves the unknown key and sends it as given."""
    async with _client(context.credentials) as client:
        page = await client.articles.latest(
            filters=ArticlesFilter.model_validate({"bogus": 1}), page_size=5
        )
    return await _page_observation("articles.latest(bogus=1 filter)", page)


BATTERY = ApiBattery(
    api="figshare",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    # Figshare metadata is CC-BY, not CC0.
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=ARTICLES,
                params={"published_since": "notadate", "page_size": PROBE_PAGE_SIZE},
            ),
            baselines={
                "unfiltered": Req(url=ARTICLES, params={"page_size": PROBE_PAGE_SIZE})
            },
            client_call=None,
            notes="Invalid date value for the typed published_since filter.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=ARTICLES,
                params={"published_sinc": "2024-01-01", "page_size": PROBE_PAGE_SIZE},
            ),
            baselines={
                "unfiltered": Req(url=ARTICLES, params={"page_size": PROBE_PAGE_SIZE}),
                "filtered": Req(
                    url=ARTICLES,
                    params={
                        "published_since": "2024-01-01",
                        "page_size": PROBE_PAGE_SIZE,
                    },
                ),
            },
            client_call=_p2_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
            notes="Misspelled published_since key passed through the client's filter model.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=ARTICLES, params={"page_size": "10000"}),
            requested_size=10000,
            documented_max=DOCUMENTED_PER_PAGE_MAX,
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="page_size=10000 is 10x the documented cap of 1000.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=ARTICLES, params={"page": "56", "page_size": "20"}),
            baselines={
                "first_page": Req(
                    url=ARTICLES, params={"page": "1", "page_size": "20"}
                ),
                "last_in_window_page": Req(
                    url=ARTICLES, params={"page": "50", "page_size": "20"}
                ),
            },
            window=DOCUMENTED_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="Offset 1100 passes the prose window of 1000; the live wall sits at 5000 and the client allows it.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{ARTICLES}/{MISSING_ARTICLE_ID}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Numeric article id that does not exist (checked live).",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=ARTICLES, params={"page_size": "1"}),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="figshare.unknown-param-ignored",
        api="figshare",
        item_ids=["figshare-06"],
        description="List routes ignore unknown query parameters instead of rejecting them.",
        expected_upstream_defect=(
            "A misspelled filter on the article list silently returns the "
            "unfiltered list."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
        raw=_unknown_param_raw,
        client=_unknown_param_client,
    ),
]
