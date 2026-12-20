"""The CORE API v3 conformance battery.

CORE v3 requires a bearer token for normal quota (``CORE_API_KEY``). Errors
arrive by HTTP status, so the battery uses ``ErrorConvention.HTTP_STATUS``.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.core import CoreClient
from bibliofabric.core.config import CoreSettings
from bibliofabric_monitor.spec import (
    ApiBattery,
    AuthResult,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
)
from bibliofabric_monitor.transport import RecordedResponse

BASE_URL = "https://api.core.ac.uk/v3"
WORKS_SEARCH = f"{BASE_URL}/search/works/"
WORKS_ITEM = f"{BASE_URL}/works"

#: Validated work id pattern that does not exist.
MISSING_WORK_ID = "999999999999"


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    key = credentials.get("CORE_API_KEY")
    return AuthResult(headers={"Authorization": f"Bearer {key}"}) if key else None


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    value = _body(response).get("totalHits")
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    results = _body(response).get("results")
    if not isinstance(results, list):
        return []
    return [
        str(item.get("id"))
        for item in results
        if isinstance(item, dict) and item.get("id") is not None
    ]


def _native_error(response: RecordedResponse) -> str | None:  # noqa: ARG001
    """CORE reports errors by HTTP status."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    value = _body(response).get("limit")
    return value if isinstance(value, int) else None


def _has_next_link(response: RecordedResponse) -> bool:
    return bool(_body(response).get("scrollId"))


def _client(credentials: Mapping[str, str]) -> CoreClient:
    return CoreClient(
        CoreSettings(_env_file=None),
        api_key=credentials.get("CORE_API_KEY") or None,
    )


async def _search_obs(
    context: ProbeContext, note: str, query: str, **kwargs: Any
) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.works.search(query=query, **kwargs)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(r.id) for r in page.results[:10] if r.id is not None],
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    return await _search_obs(
        context,
        "works.search(query='yearPublished:notayear', page_size=2)",
        "yearPublished:notayear",
        page_size=2,
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    return await _search_obs(
        context,
        "works.search(query='quantum', page_size=2, params={'limt': 1})",
        "quantum",
        page_size=2,
        params={"limt": 1},
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    return await _search_obs(
        context,
        "works.search(query='quantum', page_size=500)",
        "quantum",
        page_size=500,
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        work = await client.works.get(MISSING_WORK_ID)
    return ClientObservation(
        count=1,
        ids=[str(work.id)] if work.id is not None else [],
        note=f"works.get({MISSING_WORK_ID!r})",
    )


BATTERY = ApiBattery(
    api="core",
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
                url=WORKS_SEARCH,
                params={"q": "yearPublished:notayear", "limit": "2", "offset": "0"},
            ),
            baselines={
                "unfiltered": Req(
                    url=WORKS_SEARCH,
                    params={"q": "quantum", "limit": "2", "offset": "0"},
                )
            },
            client_call=_p1_client,
            notes="Invalid typed field value inside the CORE query string.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=WORKS_SEARCH,
                params={"q": "quantum", "limit": "2", "offset": "0", "limt": "1"},
            ),
            baselines={
                "unfiltered": Req(
                    url=WORKS_SEARCH,
                    params={"q": "quantum", "limit": "2", "offset": "0"},
                )
            },
            client_call=_p2_client,
            notes="Misspelled query parameter on /search/works/.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=WORKS_SEARCH,
                params={"q": "quantum", "limit": "500", "offset": "0"},
            ),
            requested_size=500,
            documented_max=100,
            client_call=_p3_client,
            notes="Page size above CORE's documented 100 cap.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=WORKS_SEARCH,
                params={"q": "quantum", "limit": "2", "offset": "100000"},
            ),
            baselines={
                "first_page": Req(
                    url=WORKS_SEARCH,
                    params={"q": "quantum", "limit": "2", "offset": "0"},
                )
            },
            requested_size=2,
            documented_max=100,
            client_call=None,
            notes="Deep offset request on CORE /search/works/.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{WORKS_ITEM}/{MISSING_WORK_ID}"),
            client_call=_p5_client,
            notes="Missing work id returns HTTP 404.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=WORKS_SEARCH,
                params={"q": "quantum", "limit": "1", "offset": "0"},
            ),
            notes="Descriptive: quota headers on an ordinary 200 response.",
        ),
    ],
)

TARGETED: list[TargetedProbe] = []
