"""The OpenStax CMS API conformance battery.

OpenStax exposes its book catalog via the public Wagtail v2 pages API at
``https://openstax.org/apps/cms/api/v2/pages/`` without credentials. Upstream
validation errors arrive as HTTP 200 JSON bodies with a ``message`` key and
no ``items`` key, so the convention is AD_HOC_BODY. OpenStax metadata is not
CC0, so body excerpts stay off.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.openstax import OpenStaxClient, OpenStaxSettings
from bibliofabric.openstax.dialect import BOOK_PAGE_TYPE, OPENSTAX_BASE_URL
from bibliofabric_monitor.classify import ClientOutcome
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

PAGES_URL = f"{OPENSTAX_BASE_URL}/pages/"

#: Syntactically valid page id that does not exist.
MISSING_PAGE_ID = 999999999


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    body = _body(response)
    meta = body.get("meta")
    if isinstance(meta, dict) and isinstance(meta.get("total_count"), int):
        return meta["total_count"]
    if body.get("id") is not None:
        return 1
    return None


def _ids(response: RecordedResponse) -> list[str]:
    body = _body(response)
    items = body.get("items")
    if isinstance(items, list):
        return [
            str(item["id"])
            for item in items
            if isinstance(item, dict) and item.get("id") is not None
        ]
    if body.get("id") is not None:
        return [str(body["id"])]
    return []


def _native_error(response: RecordedResponse) -> str | None:
    body = _body(response)
    if (
        "items" not in body
        and "id" not in body
        and isinstance(body.get("message"), str)
    ):
        return body["message"]
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> OpenStaxClient:
    return OpenStaxClient(
        OpenStaxSettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.books.search(
            params={"is_ap": "notabool"},
            page_size=1,
        )
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(book.id) for book in page.results[:10] if book.id is not None],
        note="books.search(params={'is_ap': 'notabool'}, page_size=1)",
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.books.search(
            params={"book_stat": "live"},
            page_size=1,
        )
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(book.id) for book in page.results[:10] if book.id is not None],
        note="books.search(params={'book_stat': 'live'}, page_size=1)",
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        book = await client.books.get(MISSING_PAGE_ID)
    return ClientObservation(
        count=1,
        ids=[str(book.id)] if book.id is not None else [],
        note=f"books.get({MISSING_PAGE_ID})",
    )


BATTERY = ApiBattery(
    api="openstax",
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
                url=PAGES_URL,
                params={
                    "type": BOOK_PAGE_TYPE,
                    "is_ap": "notabool",
                    "limit": "1",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=PAGES_URL,
                    params={"type": BOOK_PAGE_TYPE, "limit": "1"},
                )
            },
            client_call=_p1_client,
            notes="Invalid boolean value for typed filter is_ap on Wagtail pages route.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=PAGES_URL,
                params={
                    "type": BOOK_PAGE_TYPE,
                    "book_stat": "live",
                    "limit": "1",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=PAGES_URL,
                    params={"type": BOOK_PAGE_TYPE, "limit": "1"},
                ),
                "filtered": Req(
                    url=PAGES_URL,
                    params={
                        "type": BOOK_PAGE_TYPE,
                        "book_state": "live",
                        "limit": "1",
                    },
                ),
            },
            client_call=_p2_client,
            notes="Misspelled filter key book_stat instead of book_state.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=PAGES_URL,
                params={"type": BOOK_PAGE_TYPE, "limit": "2000"},
            ),
            na_reason="The entire OpenStax book catalog has fewer than 200 records, "
            "smaller than a 10x cap probe requires.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=PAGES_URL,
                params={"type": BOOK_PAGE_TYPE, "offset": "1000", "limit": "10"},
            ),
            na_reason="The OpenStax book catalog fits in one page and has no deep "
            "offset window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{PAGES_URL}{MISSING_PAGE_ID}/"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Nonexistent Wagtail page id; upstream answers HTTP 404.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=PAGES_URL,
                params={"type": BOOK_PAGE_TYPE, "limit": "1"},
            ),
            notes="Descriptive: quota headers on an ordinary 200 books listing.",
        ),
    ],
)

TARGETED: list[TargetedProbe] = []
