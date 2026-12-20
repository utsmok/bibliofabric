"""The Jisc Open Policy Finder API conformance battery.

Every Open Policy Finder route requires ``OPENPOLICYFINDER_API_KEY`` sent in
the ``x-api-key`` header and ``format=Json`` on ``/retrieve``. Data is
CC BY-NC-ND 4.0, so body excerpts stay disabled.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.openpolicyfinder import OpenPolicyFinderClient
from bibliofabric.openpolicyfinder.config import OpenPolicyFinderSettings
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

BASE_URL = "https://api.openpolicyfinder.jisc.ac.uk"
RETRIEVE_URL = f"{BASE_URL}/retrieve"
RETRIEVE_BY_ID_URL = f"{BASE_URL}/retrieve_by_id"

#: Non-existent ISSN for P5 missing-record check.
MISSING_ISSN = "0000-0000"


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    key = credentials.get("OPENPOLICYFINDER_API_KEY")
    return AuthResult(headers={"x-api-key": key}) if key else None


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _items(response: RecordedResponse) -> list[dict[str, Any]]:
    raw = _body(response).get("items")
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, dict)]


def _count(response: RecordedResponse) -> int | None:
    header = _body(response).get("header")
    if isinstance(header, dict) and isinstance(header.get("total"), int):
        return header["total"]
    return len(_items(response))


def _ids(response: RecordedResponse) -> list[str]:
    return [
        str(item.get("id")) for item in _items(response) if item.get("id") is not None
    ]


def _native_error(response: RecordedResponse) -> str | None:  # noqa: ARG001
    """Open Policy Finder reports errors by HTTP status."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    header = _body(response).get("header")
    if isinstance(header, dict) and isinstance(header.get("limit"), int):
        return header["limit"]
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    header = _body(response).get("header")
    return bool(isinstance(header, dict) and header.get("search_after"))


def _client(credentials: Mapping[str, str]) -> OpenPolicyFinderClient:
    return OpenPolicyFinderClient(
        OpenPolicyFinderSettings(_env_file=None),
        api_key=credentials.get("OPENPOLICYFINDER_API_KEY") or None,
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.journals.search(page_size=2, params={"limt": 1})
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(r.id) for r in page.results[:10] if r.id is not None],
        note="journals.search(page_size=2, params={'limt': 1})",
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.journals.search(page_size=500)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(r.id) for r in page.results[:10] if r.id is not None],
        note="journals.search(page_size=500)",
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        journal = await client.journals.get(MISSING_ISSN)
    return ClientObservation(
        count=1,
        ids=[str(journal.id)] if journal.id is not None else [],
        note=f"journals.get({MISSING_ISSN!r})",
    )


BATTERY = ApiBattery(
    api="openpolicyfinder",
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
                url=RETRIEVE_URL,
                params={
                    "item-type": "publication",
                    "format": "Json",
                    "limit": "2",
                    "offset": "0",
                    "filter": "not-json",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=RETRIEVE_URL,
                    params={
                        "item-type": "publication",
                        "format": "Json",
                        "limit": "2",
                        "offset": "0",
                    },
                )
            },
            client_call=None,
            notes="Malformed JSON filter parameter on /retrieve.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=RETRIEVE_URL,
                params={
                    "item-type": "publication",
                    "format": "Json",
                    "limit": "2",
                    "offset": "0",
                    "limt": "1",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=RETRIEVE_URL,
                    params={
                        "item-type": "publication",
                        "format": "Json",
                        "limit": "2",
                        "offset": "0",
                    },
                )
            },
            client_call=_p2_client,
            notes="Misspelled query parameter on /retrieve.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=RETRIEVE_URL,
                params={
                    "item-type": "publication",
                    "format": "Json",
                    "limit": "500",
                    "offset": "0",
                },
            ),
            requested_size=500,
            documented_max=100,
            client_call=_p3_client,
            notes="Page size above Open Policy Finder's documented 100 cap.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=RETRIEVE_URL,
                params={
                    "item-type": "publication",
                    "format": "Json",
                    "limit": "2",
                    "offset": "20000",
                },
            ),
            baselines={
                "first_page": Req(
                    url=RETRIEVE_URL,
                    params={
                        "item-type": "publication",
                        "format": "Json",
                        "limit": "2",
                        "offset": "0",
                    },
                )
            },
            requested_size=2,
            documented_max=100,
            client_call=None,
            notes="Offset beyond position-paging window (10,000).",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=RETRIEVE_BY_ID_URL,
                params={
                    "item-type": "publication",
                    "format": "Json",
                    "identifier": MISSING_ISSN,
                },
            ),
            client_call=_p5_client,
            notes="Missing publication ISSN lookup.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=RETRIEVE_URL,
                params={
                    "item-type": "publication",
                    "format": "Json",
                    "limit": "1",
                    "offset": "0",
                },
            ),
            notes="Descriptive: quota headers on an ordinary 200 response.",
        ),
    ],
)

TARGETED: list[TargetedProbe] = []
