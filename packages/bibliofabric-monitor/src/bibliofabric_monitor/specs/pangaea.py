"""The PANGAEA conformance battery.

The battery targets PANGAEA's public Elasticsearch search index
(``https://ws.pangaea.de/es/pangaea/panmd/_search``) and public DOI landing
JSON-LD route (``https://doi.pangaea.de/10.1594/PANGAEA.{n}``) without
requiring the optional ``PANGAEA_TOKEN`` (used only for moratorium downloads).
PANGAEA datasets carry mixed CC licenses, so body excerpts stay off.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.pangaea import PangaeaClient, PangaeaSettings
from bibliofabric.pangaea.dialect import (
    JSONLD_ACCEPT,
    PANGAEA_API_BASE_URL,
    PANGAEA_SEARCH_MAX_PAGE_SIZE,
    PANGAEA_SEARCH_URL,
    PANGAEA_SEARCH_WINDOW,
)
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

#: Syntactically valid PANGAEA DOI number that does not exist.
MISSING_DATASET_NUMBER = "999999999"
MISSING_DATASET_URL = f"{PANGAEA_API_BASE_URL}/10.1594/PANGAEA.{MISSING_DATASET_NUMBER}"


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    body = _body(response)
    hits = body.get("hits")
    if isinstance(hits, dict):
        total = hits.get("total")
        if isinstance(total, int):
            return total
        if isinstance(total, dict) and isinstance(total.get("value"), int):
            return total["value"]
    if body.get("@id") is not None:
        return 1
    return None


def _ids(response: RecordedResponse) -> list[str]:
    body = _body(response)
    hits = body.get("hits")
    if isinstance(hits, dict) and isinstance(hits.get("hits"), list):
        return [
            str(hit["_id"])
            for hit in hits["hits"]
            if isinstance(hit, dict) and hit.get("_id") is not None
        ]
    if body.get("@id") is not None:
        return [str(body["@id"])]
    return []


def _native_error(response: RecordedResponse) -> str | None:
    """PANGAEA reports errors by HTTP status."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _search_body(
    *,
    query: str = "temperature",
    size: int | str = 2,
    offset: int = 0,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "query": {"query_string": {"query": query}},
        "size": size,
        "from": offset,
        "_source": {"excludes": ["xml"]},
    }
    if extra:
        payload.update(extra)
    return payload


def _client(credentials: Mapping[str, str]) -> PangaeaClient:
    """Build a keyless PangaeaClient targeting public search and dataset routes."""
    return PangaeaClient(
        PangaeaSettings(_env_file=None, token=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.metadata.search(query="temperature", page_size=10000)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(hit.id) for hit in page.results[:10] if hit.id is not None],
        note="metadata.search(query='temperature', page_size=10000)",
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.metadata.search(
            query="temperature", page=1001, page_size=10
        )
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(hit.id) for hit in page.results[:10] if hit.id is not None],
        note="metadata.search(query='temperature', page=1001, page_size=10)",
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        dataset = await client.datasets.get(MISSING_DATASET_NUMBER)
    return ClientObservation(
        count=1,
        ids=[str(dataset.doi)] if dataset.doi is not None else [],
        note=f"datasets.get({MISSING_DATASET_NUMBER!r})",
    )


BATTERY = ApiBattery(
    api="pangaea",
    error_convention=ErrorConvention.HTTP_STATUS,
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
                url=PANGAEA_SEARCH_URL,
                method="POST",
                json=_search_body(size="notanumber"),
            ),
            baselines={
                "unfiltered": Req(
                    url=PANGAEA_SEARCH_URL,
                    method="POST",
                    json=_search_body(size=2),
                )
            },
            notes="Invalid integer value for typed size field in Elasticsearch POST body.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=PANGAEA_SEARCH_URL,
                method="POST",
                json=_search_body(extra={"szie": 1}),
            ),
            baselines={
                "unfiltered": Req(
                    url=PANGAEA_SEARCH_URL,
                    method="POST",
                    json=_search_body(size=2),
                )
            },
            notes="Misspelled top-level Elasticsearch body key szie.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=PANGAEA_SEARCH_URL,
                method="POST",
                json=_search_body(size=10000),
            ),
            requested_size=10000,
            documented_max=PANGAEA_SEARCH_MAX_PAGE_SIZE,
            client_call=_p3_client,
            notes="10x PANGAEA's documented 1000-hit page size.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=PANGAEA_SEARCH_URL,
                method="POST",
                json=_search_body(offset=10000, size=10),
            ),
            baselines={
                "first_page": Req(
                    url=PANGAEA_SEARCH_URL,
                    method="POST",
                    json=_search_body(offset=0, size=10),
                ),
                "last_in_window_page": Req(
                    url=PANGAEA_SEARCH_URL,
                    method="POST",
                    json=_search_body(offset=9990, size=10),
                ),
            },
            window=PANGAEA_SEARCH_WINDOW,
            expected_status=500,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="from+size > 10,000 exceeds Elasticsearch max_result_window "
            "(upstream answers 500; client guards locally with ConfigurationError).",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=MISSING_DATASET_URL,
                headers={"Accept": JSONLD_ACCEPT},
            ),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Nonexistent PANGAEA DOI number; upstream answers 404 and client raises NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=PANGAEA_SEARCH_URL,
                method="POST",
                json=_search_body(size=1),
            ),
            notes="Descriptive: quota headers on an ordinary 200 search POST.",
        ),
    ],
)

TARGETED: list[TargetedProbe] = []
