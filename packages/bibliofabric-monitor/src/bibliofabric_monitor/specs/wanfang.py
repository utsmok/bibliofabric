"""The Wanfang Data open API conformance battery.

Wanfang requires a subscription AppKey in ``WANFANG_API_KEY`` sent via the
``X-App-Key`` header. Both the search route (``openwanfang/getQuery``) and
document detail route (``openwanfang/getDoc``) accept JSON POST bodies.
Wanfang content is proprietary, so body excerpts stay off.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.wanfang import WanfangClient, WanfangSettings
from bibliofabric.wanfang.dialect import (
    DEFAULT_COLLECTIONS,
    DEFAULT_RETURNED_FIELDS,
    WANFANG_API_BASE_URL,
    WANFANG_DOC_PATH,
    WANFANG_MAX_PAGE_SIZE,
    WANFANG_MAX_WINDOW,
    WANFANG_QUERY_PATH,
)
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

QUERY_URL = f"{WANFANG_API_BASE_URL}/{WANFANG_QUERY_PATH}"
DOC_URL = f"{WANFANG_API_BASE_URL}/{WANFANG_DOC_PATH}"

#: Syntactically valid Wanfang document id that does not exist.
MISSING_DOC_ID = "monitor-nonexistent-doc-00000000"


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    key = credentials.get("WANFANG_API_KEY")
    return AuthResult(headers={"X-App-Key": key}) if key else None


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    body = _body(response)
    num_found = body.get("num_found")
    if isinstance(num_found, int):
        return num_found
    docs = body.get("documents")
    if isinstance(docs, list):
        return len(docs)
    if "fields" in body:
        fields = body.get("fields")
        return 1 if isinstance(fields, dict) and fields else 0
    return None


def _ids(response: RecordedResponse) -> list[str]:
    docs = _body(response).get("documents")
    if not isinstance(docs, list):
        return []
    ids: list[str] = []
    for doc in docs:
        if not isinstance(doc, dict):
            continue
        doc_id = doc.get("Id") or doc.get("id")
        if doc_id is None and isinstance(doc.get("fields"), dict):
            id_field = doc["fields"].get("Id")
            if isinstance(id_field, dict):
                doc_id = id_field.get("stringValue")
        if doc_id is not None:
            ids.append(str(doc_id))
    return ids


def _native_error(response: RecordedResponse) -> str | None:
    body = _body(response)
    code = body.get("code")
    if isinstance(code, int) and code not in (0, 200):
        return str(body.get("message") or body.get("msg") or f"code={code}")
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _query_body(
    *,
    query: str = "人工智能",
    start: int = 0,
    rows: int = 2,
    filters: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "collections": list(DEFAULT_COLLECTIONS),
        "query": query,
        "start": start,
        "rows": rows,
        "returned_fields": list(DEFAULT_RETURNED_FIELDS),
    }
    if filters is not None:
        payload["filters"] = filters
    return payload


def _client(credentials: Mapping[str, str]) -> WanfangClient:
    return WanfangClient(
        WanfangSettings(_env_file=None, api_key=None),
        api_key=credentials.get("WANFANG_API_KEY") or None,
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _search_obs(
    context: ProbeContext, note: str, query: str, **kwargs: Any
) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.works.search(query=query, **kwargs)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(work.id) for work in page.results[:10] if work.id is not None],
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    return await _search_obs(
        context,
        "works.search(query='人工智能', filters={'PublishYear': 'notayear'}, page_size=2)",
        "人工智能",
        filters={"PublishYear": "notayear"},
        page_size=2,
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    return await _search_obs(
        context,
        "works.search(query='人工智能', page_size=1000)",
        "人工智能",
        page_size=1000,
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    return await _search_obs(
        context,
        "works.search(query='人工智能', page=51, page_size=100)",
        "人工智能",
        page=51,
        page_size=100,
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        work = await client.works.get(MISSING_DOC_ID)
    return ClientObservation(
        count=1,
        ids=[str(work.id)] if work.id is not None else [],
        note=f"works.get({MISSING_DOC_ID!r})",
    )


BATTERY = ApiBattery(
    api="wanfang",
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
                url=QUERY_URL,
                method="POST",
                json=_query_body(
                    filters=[{"field": "PublishYear", "value": "notayear"}]
                ),
            ),
            baselines={
                "unfiltered": Req(
                    url=QUERY_URL,
                    method="POST",
                    json=_query_body(),
                )
            },
            client_call=_p1_client,
            notes="Invalid typed year value in filters[0] (PublishYear='notayear').",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=QUERY_URL,
                method="POST",
                json=_query_body(filters=[{"field": "PublishYaer", "value": "2024"}]),
            ),
            baselines={
                "unfiltered": Req(
                    url=QUERY_URL,
                    method="POST",
                    json=_query_body(),
                ),
                "filtered": Req(
                    url=QUERY_URL,
                    method="POST",
                    json=_query_body(
                        filters=[{"field": "PublishYear", "value": "2024"}]
                    ),
                ),
            },
            notes="Misspelled filter field PublishYaer instead of PublishYear.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=QUERY_URL,
                method="POST",
                json=_query_body(rows=1000),
            ),
            requested_size=1000,
            documented_max=WANFANG_MAX_PAGE_SIZE,
            client_call=_p3_client,
            notes="10x the documented maximum page size of 100.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=QUERY_URL,
                method="POST",
                json=_query_body(start=5000, rows=10),
            ),
            baselines={
                "first_page": Req(
                    url=QUERY_URL,
                    method="POST",
                    json=_query_body(start=0, rows=10),
                ),
                "last_in_window_page": Req(
                    url=QUERY_URL,
                    method="POST",
                    json=_query_body(start=4990, rows=10),
                ),
            },
            window=WANFANG_MAX_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Start offset 5000 crosses Wanfang's 5000-record window; client guards locally.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=DOC_URL,
                method="POST",
                json={
                    "collection": "OpenPeriodical",
                    "id": MISSING_DOC_ID,
                    "returned_fields": list(DEFAULT_RETURNED_FIELDS),
                },
            ),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Nonexistent document id on getDoc; client raises NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=QUERY_URL,
                method="POST",
                json=_query_body(rows=1),
            ),
            notes="Descriptive: quota headers on an ordinary 200 search response.",
        ),
    ],
)

TARGETED: list[TargetedProbe] = []
