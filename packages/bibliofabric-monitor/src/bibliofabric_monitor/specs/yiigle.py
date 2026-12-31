"""The Yiigle (Chinese Medical Journals) conformance battery.

Yiigle serves search via a single JSON POST route at
``https://www.yiigle.com/apiVue/search/searchList`` without credentials.
Errors arrive inside HTTP 200 JSON envelopes when ``code != 200``, so the
convention is AD_HOC_BODY. Content is proprietary, so body excerpts stay off.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.yiigle import YiigleClient, YiigleSettings
from bibliofabric.yiigle.dialect import (
    YIIGLE_API_BASE_URL,
    YIIGLE_MAX_PAGE_SIZE,
    YIIGLE_SEARCH_PATH,
)
from bibliofabric_monitor.spec import (
    ApiBattery,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
)
from bibliofabric_monitor.transport import RecordedResponse

SEARCH_URL = f"{YIIGLE_API_BASE_URL}/{YIIGLE_SEARCH_PATH}"

#: Representative medical search query with a large result set.
EXAMPLE_QUERY = "慢性病"
SUCCESS_CODE = 200


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _result(response: RecordedResponse) -> dict[str, Any]:
    data = _body(response).get("data")
    if not isinstance(data, dict):
        return {}
    result = data.get("result")
    return result if isinstance(result, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    total = _result(response).get("searchTotal")
    return total if isinstance(total, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    infos = _result(response).get("infos")
    if not isinstance(infos, list):
        return []
    return [
        str(item["artId"])
        for item in infos
        if isinstance(item, dict) and item.get("artId") is not None
    ]


def _native_error(response: RecordedResponse) -> str | None:
    body = _body(response)
    code = body.get("code")
    if isinstance(code, int) and code != SUCCESS_CODE:
        return str(body.get("message") or body.get("msg") or f"code={code}")
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _search_body(
    *,
    query: str = EXAMPLE_QUERY,
    page: int = 1,
    page_size: int = 1,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "searchType": "pt",
        "isAggregations": "N",
        "queryString": query,
        "searchText": query,
        "page": page,
        "pageSize": page_size,
    }
    if extra:
        payload.update(extra)
    return payload


def _client(credentials: Mapping[str, str]) -> YiigleClient:
    return YiigleClient(
        YiigleSettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.works.search(query=EXAMPLE_QUERY, page_size=1000)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(item.id) for item in page.results[:10] if item.id is not None],
        note=f"works.search(query={EXAMPLE_QUERY!r}, page_size=1000)",
    )


BATTERY = ApiBattery(
    api="yiigle",
    error_convention=ErrorConvention.AD_HOC_BODY,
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
                method="POST",
                json=_search_body(),
            ),
            na_reason="Yiigle's searchList route exposes no typed filter parameters.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=SEARCH_URL,
                method="POST",
                json=_search_body(extra={"bogusFilter": "2024"}),
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL,
                    method="POST",
                    json=_search_body(),
                )
            },
            notes="Unknown JSON body key bogusFilter sent alongside a valid search.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=SEARCH_URL,
                method="POST",
                json=_search_body(page_size=1000),
            ),
            requested_size=1000,
            documented_max=YIIGLE_MAX_PAGE_SIZE,
            client_call=_p3_client,
            notes="10x the verified 100-row pageSize bound.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=SEARCH_URL,
                method="POST",
                json=_search_body(),
            ),
            na_reason="Yiigle documents no paging window cap on searchList.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=SEARCH_URL,
                method="POST",
                json=_search_body(),
            ),
            na_reason="Yiigle exposes no per-record lookup route.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=SEARCH_URL,
                method="POST",
                json=_search_body(),
            ),
            notes="Descriptive: quota headers on an ordinary 200 searchList POST.",
        ),
    ],
)

TARGETED: list[TargetedProbe] = []
