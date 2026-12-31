"""The OpenAlex conformance battery and targeted probes.

OpenAlex signals errors with HTTP statuses (403 for bad queries, 404 for
missing records), so the convention is HTTP_STATUS and ``native_error``
always reports None. Work metadata is CC0, so body excerpts are allowed.
Requests are metered per call, so every battery page stays at
``per_page=1`` unless the probe needs more, and the runner's baseline
cache reuses the unfiltered request across cases.
"""

from collections.abc import Mapping

from bibliofabric.openalex import OpenAlexClient
from bibliofabric.openalex.config import OpenAlexSettings
from bibliofabric.openalex.models import Work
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

BASE_URL = "https://api.openalex.org"
WORKS = f"{BASE_URL}/works"

#: OpenAlex documents 100 as the supported per_page maximum.
DOCUMENTED_PER_PAGE_MAX = 100
#: Basic paging serves at most page * per_page = 10,000 results.
BASIC_PAGING_WINDOW = 10_000


#: Ordinary-success status for descriptive checks.
HTTP_OK = 200


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    """Send the API key as the ``api_key`` query parameter when configured."""
    api_key = credentials.get("OPENALEX_API_KEY")
    if not api_key:
        return None
    return AuthResult(params={"api_key": api_key})


def _auth_params(credentials: Mapping[str, str]) -> dict[str, str]:
    auth = _auth(credentials)
    return dict(auth.params) if auth is not None else {}


def _client(credentials: Mapping[str, str]) -> OpenAlexClient:
    """Build an OpenAlexClient from the host credentials."""
    return OpenAlexClient(
        OpenAlexSettings(api_key=credentials.get("OPENALEX_API_KEY"), _env_file=None)
    )


def _count(response: RecordedResponse) -> int | None:
    value = response.json().get("meta", {}).get("count")
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    results = response.json().get("results", [])
    return [
        str(item.get("id"))
        for item in results
        if isinstance(item, dict) and item.get("id")
    ]


def _native_error(response: RecordedResponse) -> None:  # noqa: RET501 - extractor contract needs a callable
    """OpenAlex reports errors by status, not in the body."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    value = response.json().get("meta", {}).get("per_page")
    return value if isinstance(value, int) else None


def _has_next_link(response: RecordedResponse) -> bool:
    return response.json().get("meta", {}).get("next_cursor") is not None


async def _page_observation(
    credentials: Mapping[str, str], note: str, page: Page[Work]
) -> ClientObservation:
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(work.id) for work in page.results[:10] if work.id],
        note=note,
    )


async def _search_count(
    context: ProbeContext, note: str, filters: dict[str, str]
) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.works.search(filters=filters, page_size=1)
    return await _page_observation(context.credentials, note, page)


async def _p1_client(context: ProbeContext) -> ClientObservation:
    return await _search_count(
        context,
        "works.search({'publication_year': 'notanumber'})",
        {"publication_year": "notanumber"},
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    return await _search_count(
        context,
        "works.search({'publication_yaer': '2020'})",
        {"publication_yaer": "2020"},
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.works.search(page_size=1000)
    return await _page_observation(
        context.credentials, "works.search(page_size=1000)", page
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.works.search(page=501, page_size=20)
    return await _page_observation(
        context.credentials, "works.search(page=501, page_size=20)", page
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        work = await client.works.get("W99999999999")
    return ClientObservation(
        count=1, ids=[str(work.id)], note="works.get('W99999999999')"
    )


async def _bare(
    context: ProbeContext, ref: str, req: Req
) -> tuple[int | None, dict[str, int | str | None]]:
    """Send one bare request with auth merged; return (status, count details)."""
    merged = Req(
        url=req.url,
        method=req.method,
        params={**_auth_params(context.credentials), **req.params},
        headers=dict(req.headers),
    )
    outcome = await context.client.send(ref, merged)
    if outcome.response is None:
        return None, {"problem": outcome.problem or "transport_error"}
    status = outcome.response.status_code
    return status, {"status": status, "count": _count(outcome.response)}


async def _subwork_raw(context: ProbeContext) -> Observation:
    """Bare probe of the parent_works.link_type:subwork zero-result defect."""
    status, details = await _bare(
        context,
        "openalex.parent-works-subwork.raw",
        Req(
            url=WORKS,
            params={"filter": "parent_works.link_type:subwork", "per_page": "1"},
        ),
    )
    count = details.get("count")
    if status != HTTP_OK or count is None:
        problem = f"http_{status}" if status != HTTP_OK else "unreadable_count"
        return Observation(reproduced=None, details={**details, "problem": problem})
    return Observation(reproduced=count == 0, details=details)


async def _subwork_client(context: ProbeContext) -> ClientObservation:
    return await _search_count(
        context,
        "works.search({'parent_works.link_type': 'subwork'})",
        {"parent_works.link_type": "subwork"},
    )


#: A work with fulltext links, its first author, and a Wellcome funder id:
#: the three records the stale-spec probe compares against the live fields.
SPEC_CHECK_WORK = "W2100837269"
SPEC_CHECK_AUTHOR = "A5030122660"
SPEC_CHECK_FUNDER = "F4320311904"


def _record_keys(response: RecordedResponse) -> frozenset[str]:
    try:
        body = response.json()
    except ValueError:
        return frozenset()
    return frozenset(body) if isinstance(body, dict) else frozenset()


async def _spec_stale_raw(context: ProbeContext) -> Observation:
    """Compare the live record fields against the published spec's names."""
    details: dict[str, object] = {}
    results: dict[str, tuple[bool, bool]] = {}
    for label, url, expected_present, expected_absent in (
        ("work", f"{WORKS}/{SPEC_CHECK_WORK}", "content_urls", "content_url"),
        ("author", f"{BASE_URL}/authors/{SPEC_CHECK_AUTHOR}", None, "longest_name"),
        (
            "funder",
            f"{BASE_URL}/funders/{SPEC_CHECK_FUNDER}",
            "awards_count",
            "grants_count",
        ),
    ):
        outcome = await context.client.send(
            f"openalex.spec-stale-fields.raw.{label}",
            Req(url=url, params=_auth_params(context.credentials)),
        )
        if outcome.response is None:
            details["problem"] = outcome.problem or "transport_error"
            return Observation(reproduced=None, details=details)
        status = outcome.response.status_code
        keys = _record_keys(outcome.response)
        if status != HTTP_OK or not keys:
            details[label] = {"status": status}
            details["problem"] = f"unobservable_{label}"
            return Observation(reproduced=None, details=details)
        has_expected = expected_present is None or expected_present in keys
        lacks_stale = expected_absent not in keys
        results[label] = (has_expected, lacks_stale)
        details[label] = {"status": status, "fields_ok": has_expected and lacks_stale}
    details["checks"] = results
    return Observation(
        reproduced=all(all(pair) for pair in results.values()),
        details=details,
    )


BATTERY = ApiBattery(
    api="openalex",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=_auth,
    min_interval=1.0,
    license_allows_excerpt=True,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=WORKS,
                params={"filter": "publication_year:notanumber", "per_page": "1"},
            ),
            baselines={"unfiltered": Req(url=WORKS, params={"per_page": "1"})},
            client_call=_p1_client,
            notes="Invalid value for a typed filter (publication_year is an int); "
            "OpenAlex is expected to answer 403, but a silent path returns the "
            "unfiltered count or zero.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=WORKS,
                params={"filter": "publication_yaer:2020", "per_page": "1"},
            ),
            baselines={
                "unfiltered": Req(url=WORKS, params={"per_page": "1"}),
                "filtered": Req(
                    url=WORKS,
                    params={"filter": "publication_year:2020", "per_page": "1"},
                ),
            },
            client_call=_p2_client,
            notes="Typo of a real filter name, sent in OpenAlex's filter= syntax.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=WORKS, params={"per_page": "1000"}),
            requested_size=1000,
            documented_max=DOCUMENTED_PER_PAGE_MAX,
            client_call=_p3_client,
            notes="Ten times the documented per_page maximum, on the unfiltered "
            "works list whose total exceeds the request.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=WORKS, params={"page": "501", "per_page": "20"}),
            baselines={
                "first_page": Req(url=WORKS, params={"page": "1", "per_page": "20"}),
                "last_in_window_page": Req(
                    url=WORKS, params={"page": "500", "per_page": "20"}
                ),
            },
            requested_size=20,
            documented_max=20,
            window=BASIC_PAGING_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="One page past the 10,000-result basic-paging window; the client "
            "guards page * page_size > 10,000 with a ConfigurationError.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{WORKS}/W99999999999"),
            client_call=_p5_client,
            notes="Syntactically valid OpenAlex work ID that does not exist.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=WORKS, params={"per_page": "1"}),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="openalex.parent-works-subwork",
        api="openalex",
        item_ids=["openalex-14"],
        description=(
            "The part-of link-type rename went live on 7 December 2026, and"
            " parent_works.link_type:subwork matched 31.3 million works on"
            " 2026-12-19. This probe reports the defect when the filter"
            " returns zero results again."
        ),
        expected_upstream_defect=(
            "The filter answers HTTP 200 with zero results, the API's silent"
            " answer for a filter value it does not know."
        ),
        raw=_subwork_raw,
        client=_subwork_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="openalex.spec-stale-fields",
        api="openalex",
        item_ids=["openalex-02"],
        description=(
            "The published OpenAlex spec still models content_url,"
            " longest_name on authors, and grants_count on funders. The live"
            " API serves content_urls, has no longest_name, and renamed"
            " grants_count to awards_count, so a consumer that follows the"
            " spec reads absent values."
        ),
        expected_upstream_defect=(
            "A consumer that follows the published spec reads content_url,"
            " longest_name, and grants_count from live records and stores"
            " nothing, because the API no longer serves those field names."
        ),
        raw=_spec_stale_raw,
        client=None,
        repeats=1,
    ),
]
