"""The BASE HTTP Search Interface conformance battery.

BASE requires either a whitelisted IP address or ``BASE_API_KEY`` sent as the
``apikey`` query parameter, and enforces a 1 QPS rate limit. Responses arrive
as Solr XML; errors may arrive as HTTP statuses or inside an XML ``<error>``
root. Repository metadata carries mixed licenses, so body excerpts stay off.
"""

import xml.etree.ElementTree as ET
from collections.abc import Mapping
from typing import Any

from bibliofabric.base import BaseClient, BaseSettings
from bibliofabric.base.dialect import BASE_API_BASE_URL, BASE_SEARCH_PATH
from bibliofabric_monitor.classify import ClientOutcome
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

SEARCH_URL = f"{BASE_API_BASE_URL}{BASE_SEARCH_PATH}"

#: Documented maximum hits per PerformSearch request.
DOCUMENTED_MAX_HITS = 125
#: Documented offset window (offset 0 to 999).
DOCUMENTED_WINDOW = 1000
#: Syntactically valid dcdocid that does not exist.
MISSING_DOC_ID = "monitor-nonexistent-dcdocid-00000000"


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    key = credentials.get("BASE_API_KEY")
    return AuthResult(params={"apikey": key}) if key else None


def _xml_root(response: RecordedResponse) -> ET.Element | None:
    try:
        return ET.fromstring(response.text())
    except ET.ParseError:
        return None


def _count(response: RecordedResponse) -> int | None:
    root = _xml_root(response)
    if root is None:
        return None
    result = root.find("result")
    if result is not None:
        num_found = result.attrib.get("numFound")
        if num_found is not None and num_found.isdigit():
            return int(num_found)
        docs = result.findall("doc")
        return len(docs)
    return None


def _ids(response: RecordedResponse) -> list[str]:
    root = _xml_root(response)
    if root is None:
        return []
    result = root.find("result")
    if result is None:
        return []
    ids: list[str] = []
    for doc in result.findall("doc"):
        for field in doc.findall("str"):
            if field.attrib.get("name") == "dcdocid" and field.text:
                ids.append(field.text.strip())
                break
    return ids


def _native_error(response: RecordedResponse) -> str | None:
    root = _xml_root(response)
    if root is None:
        return None
    if root.tag == "error":
        text = "".join(root.itertext()).strip()
        return text or "BASE XML error"
    error_el = root.find("error")
    if error_el is not None:
        text = "".join(error_el.itertext()).strip()
        return text or "BASE XML error"
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> BaseClient:
    return BaseClient(
        BaseSettings(_env_file=None, api_key=None),
        api_key=credentials.get("BASE_API_KEY") or None,
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _search_obs(
    context: ProbeContext, note: str, query: str, **kwargs: Any
) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.documents.search(query=query, **kwargs)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(doc.id) for doc in page.results[:10] if doc.id is not None],
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    return await _search_obs(
        context,
        "documents.search(query='climate', filters={'dcyear': 'notayear'}, page_size=2)",
        "climate",
        filters={"dcyear": "notayear"},
        page_size=2,
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    return await _search_obs(
        context,
        "documents.search(query='climate', page_size=1250)",
        "climate",
        page_size=1250,
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    return await _search_obs(
        context,
        "documents.search(query='climate', page=20, page_size=100)",
        "climate",
        page=20,
        page_size=100,
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        doc = await client.documents.get(MISSING_DOC_ID)
    return ClientObservation(
        count=1,
        ids=[str(doc.id)] if doc.id is not None else [],
        note=f"documents.get({MISSING_DOC_ID!r})",
    )


BATTERY = ApiBattery(
    api="base",
    error_convention=ErrorConvention.AD_HOC_BODY,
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
                params={
                    "func": "PerformSearch",
                    "query": "climate",
                    "f_dcyear": "notayear",
                    "hits": "2",
                    "offset": "0",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL,
                    params={
                        "func": "PerformSearch",
                        "query": "climate",
                        "hits": "2",
                        "offset": "0",
                    },
                )
            },
            client_call=_p1_client,
            notes="Invalid typed year value in facet refinement parameter f_dcyear.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=SEARCH_URL,
                params={
                    "func": "PerformSearch",
                    "query": "climate",
                    "f_dcyer": "2024",
                    "hits": "2",
                    "offset": "0",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL,
                    params={
                        "func": "PerformSearch",
                        "query": "climate",
                        "hits": "2",
                        "offset": "0",
                    },
                ),
                "filtered": Req(
                    url=SEARCH_URL,
                    params={
                        "func": "PerformSearch",
                        "query": "climate",
                        "f_dcyear": "2024",
                        "hits": "2",
                        "offset": "0",
                    },
                ),
            },
            notes="Misspelled facet refinement parameter f_dcyer instead of f_dcyear.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=SEARCH_URL,
                params={
                    "func": "PerformSearch",
                    "query": "climate",
                    "hits": "1250",
                    "offset": "0",
                },
            ),
            requested_size=1250,
            documented_max=DOCUMENTED_MAX_HITS,
            client_call=_p3_client,
            notes="10x the documented maximum hits=125 per request.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=SEARCH_URL,
                params={
                    "func": "PerformSearch",
                    "query": "climate",
                    "hits": "10",
                    "offset": "2000",
                },
            ),
            baselines={
                "first_page": Req(
                    url=SEARCH_URL,
                    params={
                        "func": "PerformSearch",
                        "query": "climate",
                        "hits": "10",
                        "offset": "0",
                    },
                ),
                "last_in_window_page": Req(
                    url=SEARCH_URL,
                    params={
                        "func": "PerformSearch",
                        "query": "climate",
                        "hits": "10",
                        "offset": "990",
                    },
                ),
            },
            window=DOCUMENTED_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Offset 2000 exceeds BASE's documented 0..999 offset window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=SEARCH_URL,
                params={
                    "func": "PerformSearch",
                    "query": f"dcdocid:{MISSING_DOC_ID}",
                    "hits": "1",
                    "offset": "0",
                },
            ),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Lookup of a nonexistent dcdocid; client maps empty result to NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=SEARCH_URL,
                params={
                    "func": "PerformSearch",
                    "query": "climate",
                    "hits": "1",
                    "offset": "0",
                },
            ),
            notes="Descriptive: quota headers on an ordinary 200 PerformSearch response.",
        ),
    ],
)

TARGETED: list[TargetedProbe] = []
