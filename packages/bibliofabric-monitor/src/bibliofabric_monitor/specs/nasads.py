"""The NASA ADS Developer API conformance battery.

Every NASA ADS route requires a bearer token (``NASADS_API_TOKEN``). The API
uses Solr-style envelopes and reports errors by HTTP status.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.nasads import NasAdsClient
from bibliofabric.nasads.config import NasAdsSettings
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

BASE_URL = "https://api.adsabs.harvard.edu/v1"
SEARCH_URL = f"{BASE_URL}/search/query"

#: Syntactically valid bibcode that does not exist in ADS.
MISSING_BIBCODE = "2099ZZZZZ9999Z"


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    token = credentials.get("NASADS_API_TOKEN")
    return AuthResult(headers={"Authorization": f"Bearer {token}"}) if token else None


def _response_block(response: RecordedResponse) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    block = body.get("response") if isinstance(body, dict) else None
    return block if isinstance(block, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    value = _response_block(response).get("numFound")
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    docs = _response_block(response).get("docs")
    if not isinstance(docs, list):
        return []
    return [
        str(doc.get("bibcode"))
        for doc in docs
        if isinstance(doc, dict) and doc.get("bibcode")
    ]


def _native_error(response: RecordedResponse) -> str | None:  # noqa: ARG001
    """ADS reports errors by HTTP status."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    try:
        body = response.json()
    except ValueError:
        return None
    header = body.get("responseHeader") if isinstance(body, dict) else None
    params = header.get("params") if isinstance(header, dict) else None
    rows = params.get("rows") if isinstance(params, dict) else None
    if isinstance(rows, str) and rows.isdigit():
        return int(rows)
    return rows if isinstance(rows, int) else None


def _has_next_link(response: RecordedResponse) -> bool:
    try:
        body = response.json()
    except ValueError:
        return False
    return bool(isinstance(body, dict) and body.get("nextCursorMark"))


def _client(credentials: Mapping[str, str]) -> NasAdsClient:
    return NasAdsClient(
        NasAdsSettings(_env_file=None),
        token=credentials.get("NASADS_API_TOKEN") or None,
    )


async def _search_obs(
    context: ProbeContext, note: str, query: str, **kwargs: Any
) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.records.search(query=query, **kwargs)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(r.bibcode) for r in page.results[:10] if r.bibcode],
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    return await _search_obs(
        context,
        "records.search(query='year:notayear', page_size=2)",
        "year:notayear",
        page_size=2,
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    return await _search_obs(
        context,
        "records.search(query='black hole', page_size=2, params={'rowz': 1})",
        "black hole",
        page_size=2,
        params={"rowz": 1},
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    return await _search_obs(
        context,
        "records.search(query='black hole', page_size=5000)",
        "black hole",
        page_size=5000,
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.records.get(MISSING_BIBCODE)
    return ClientObservation(
        count=1,
        ids=[str(record.bibcode)] if record.bibcode else [],
        note=f"records.get({MISSING_BIBCODE!r})",
    )


BATTERY = ApiBattery(
    api="nasads",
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
                url=SEARCH_URL,
                params={"q": "year:notayear", "fl": "bibcode", "rows": "2"},
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL,
                    params={"q": "black hole", "fl": "bibcode", "rows": "2"},
                )
            },
            client_call=_p1_client,
            notes="Invalid typed field value in Solr query.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=SEARCH_URL,
                params={
                    "q": "black hole",
                    "fl": "bibcode",
                    "rows": "2",
                    "rowz": "1",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL,
                    params={"q": "black hole", "fl": "bibcode", "rows": "2"},
                )
            },
            client_call=_p2_client,
            notes="Misspelled query parameter on /search/query.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=SEARCH_URL,
                params={"q": "black hole", "fl": "bibcode", "rows": "5000"},
            ),
            requested_size=5000,
            documented_max=2000,
            client_call=_p3_client,
            notes="Page size above ADS documented 2000 rows maximum.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=SEARCH_URL,
                params={
                    "q": "black hole",
                    "fl": "bibcode",
                    "rows": "2",
                    "start": "100000",
                },
            ),
            baselines={
                "first_page": Req(
                    url=SEARCH_URL,
                    params={
                        "q": "black hole",
                        "fl": "bibcode",
                        "rows": "2",
                        "start": "0",
                    },
                )
            },
            requested_size=2,
            documented_max=2000,
            client_call=None,
            notes="Deep offset request on ADS /search/query.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=SEARCH_URL,
                params={
                    "q": f"bibcode:{MISSING_BIBCODE}",
                    "fl": "bibcode",
                    "rows": "1",
                },
            ),
            client_call=_p5_client,
            notes="Missing bibcode lookup.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=SEARCH_URL,
                params={"q": "black hole", "fl": "bibcode", "rows": "1"},
            ),
            notes="Descriptive: X-RateLimit-* quota headers on ordinary 200.",
        ),
    ],
)

TARGETED: list[TargetedProbe] = []
