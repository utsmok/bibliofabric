"""The DBLP search API conformance battery and targeted probes.

DBLP sits behind an Anubis challenge gate; requests without a valid session
cookie receive HTTP 202 with an HTML challenge page. The monitor NEVER solves
anti-bot or proof-of-work challenges automatically: optional ``DBLP_COOKIE``
from credentials may be supplied manually, and otherwise unchallenged HTTP 202
answers classify as ``INCONCLUSIVE``.
"""

from collections.abc import Mapping
from typing import Any

import httpx

from bibliofabric.dblp import DblpClient
from bibliofabric.dblp.config import DblpSettings
from bibliofabric_monitor.spec import (
    LOUD_REJECTION_STATUSES,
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

BASE_URL = "https://dblp.org/search/publ/api"

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200

#: The FAQ documents h=1000 as the page-size cap; the live API serves at
#: most 100 hits per request. The probe asks for the documented maximum.
DOCUMENTED_H_MAX = 1000


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    """Send user-supplied ``DBLP_COOKIE`` when configured; otherwise anonymous."""
    cookie = credentials.get("DBLP_COOKIE")
    return AuthResult(headers={"cookie": cookie}) if cookie else None


def _auth_headers(credentials: Mapping[str, str]) -> dict[str, str]:
    auth = _auth(credentials)
    return dict(auth.headers) if auth is not None else {}


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _hits(response: RecordedResponse) -> dict[str, Any]:
    result = _body(response).get("result", {})
    hits = result.get("hits") if isinstance(result, dict) else None
    return hits if isinstance(hits, dict) else {}


def _as_int(value: Any) -> int | None:
    return int(value) if isinstance(value, str) and value.isdigit() else None


def _count(response: RecordedResponse) -> int | None:
    return _as_int(_hits(response).get("@total"))


def _ids(response: RecordedResponse) -> list[str]:
    entries = _hits(response).get("hit", [])
    entries = entries if isinstance(entries, list) else [entries]
    ids = []
    for entry in entries:
        if isinstance(entry, dict):
            info = entry.get("info", {})
            if isinstance(info, dict) and info.get("key"):
                ids.append(str(info["key"]))
    return ids


def _native_error(response: RecordedResponse) -> None:  # noqa: RET501 - extractor contract needs a callable
    """DBLP reports errors by status, not in the body."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return _as_int(_hits(response).get("@sent"))


def _has_next_link(response: RecordedResponse) -> bool:  # noqa: ARG001
    return False


def _warmed_client(credentials: Mapping[str, str]) -> DblpClient:
    headers = _auth_headers(credentials)
    http_client = (
        httpx.AsyncClient(headers={"cookie": headers["cookie"]}) if headers else None
    )
    return DblpClient(DblpSettings(_env_file=None), http_client=http_client)


async def _search_page(
    context: ProbeContext, note: str, query: str, **kwargs: Any
) -> ClientObservation:
    async with _warmed_client(context.credentials) as client:
        page = await client.publications.search(query=query, **kwargs)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(r.key) for r in page.results[:10] if r.key],
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    return await _search_page(
        context,
        "publications.search(query='machine learning year:abcdefgh', page_size=100)",
        "machine learning year:abcdefgh",
        page_size=100,
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    return await _search_page(
        context,
        "publications.search(query='machine learning yaer:2024', page_size=100)",
        "machine learning yaer:2024",
        page_size=100,
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    return await _search_page(
        context,
        "publications.search(query='machine learning', page_size=1000)",
        "machine learning",
        page_size=1000,
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _warmed_client(context.credentials) as client:
        record = await client.records.get("journals/zzzznonexistent-abc123")
    return ClientObservation(
        count=1, ids=[str(record.key)], note="records.get(missing key)"
    )


BATTERY = ApiBattery(
    api="dblp",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=_auth,
    min_interval=1.0,
    # dblp's stated reuse terms do not confirm body excerpts yet; keep
    # them out of published data until the license is confirmed.
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=BASE_URL,
                params={
                    "q": "machine learning year:abcdefgh",
                    "h": "100",
                    "format": "json",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=BASE_URL,
                    params={"q": "machine learning", "h": "100", "format": "json"},
                )
            },
            client_call=_p1_client,
            notes="Invalid value for the typed year field inside the query; live "
            "answers 200 with hits.@total 0.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=BASE_URL,
                params={
                    "q": "machine learning yaer:2024",
                    "h": "100",
                    "format": "json",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=BASE_URL,
                    params={"q": "machine learning", "h": "100", "format": "json"},
                ),
                "filtered": Req(
                    url=BASE_URL,
                    params={
                        "q": "machine learning year:2024",
                        "h": "100",
                        "format": "json",
                    },
                ),
            },
            client_call=_p2_client,
            notes="Typo of a real query field; CompleteSearch treats the misspelt "
            "field as free text.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=BASE_URL,
                params={"q": "machine learning", "h": "1000", "format": "json"},
            ),
            requested_size=DOCUMENTED_H_MAX,
            documented_max=DOCUMENTED_H_MAX,
            client_call=_p3_client,
            notes="The FAQ documents h=1000 as the cap; the live API serves at most "
            "100 hits per request (hits.@sent 100) without an error.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=BASE_URL,
                params={
                    "q": "machine learning",
                    "h": "100",
                    "f": "60000",
                    "format": "json",
                },
            ),
            baselines={
                "first_page": Req(
                    url=BASE_URL,
                    params={
                        "q": "machine learning",
                        "h": "100",
                        "f": "0",
                        "format": "json",
                    },
                )
            },
            requested_size=100,
            documented_max=100,
            client_call=None,
            notes="Offset 60,000 against 95,525 matched hits; live answers hits.@sent "
            "0, so records at that depth are unreachable while the reported total "
            "claims they exist.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url="https://dblp.org/rec/journals/zzzznonexistent-abc123.xml"),
            client_call=_p5_client,
            notes="Syntactically valid record key that does not exist; the record "
            "page answers 404 with an HTML error page.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=BASE_URL, params={"q": "quantum", "h": "1", "format": "json"}
            ),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)


async def _unknown_param_raw(context: ProbeContext) -> Observation:
    headers = _auth_headers(context.credentials)
    details: dict[str, Any] = {}
    counts: dict[str, int | None] = {}
    statuses: dict[str, int] = {}
    for label, params in (
        ("plain", {"q": "machine learning", "h": "2", "format": "json"}),
        (
            "extra",
            {"q": "machine learning", "h": "2", "format": "json", "zzzz": "bogus"},
        ),
    ):
        outcome = await context.client.send(
            f"dblp.unknown-param-ignored.raw.{label}",
            Req(url=BASE_URL, params=params, headers=headers),
        )
        if outcome.response is None:
            details["problem"] = outcome.problem or "transport_error"
            return Observation(reproduced=None, details=details)
        counts[label] = _count(outcome.response)
        statuses[label] = outcome.response.status_code
    details["totals"] = counts
    details["statuses"] = statuses
    if statuses.get("plain") != HTTP_OK:
        details["problem"] = f"http_{statuses.get('plain')}_plain"
        return Observation(reproduced=None, details=details)
    if counts.get("plain") is None:
        details["problem"] = "unreadable_count_plain"
        return Observation(reproduced=None, details=details)
    extra_status = statuses.get("extra")
    if extra_status != HTTP_OK:
        if extra_status in LOUD_REJECTION_STATUSES:
            # A loud rejection of the bogus parameter is not silence.
            return Observation(reproduced=False, details=details)
        details["problem"] = f"http_{extra_status}_extra"
        return Observation(reproduced=None, details=details)
    if counts.get("extra") is None:
        details["problem"] = "unreadable_count_extra"
        return Observation(reproduced=None, details=details)
    return Observation(reproduced=counts["plain"] == counts["extra"], details=details)


TARGETED = [
    TargetedProbe(
        probe_id="dblp.unknown-param-ignored",
        api="dblp",
        item_ids=["dblp-06"],
        description=(
            "Unknown query parameters are ignored: the answer matches a request "
            "without them."
        ),
        expected_upstream_defect=(
            "Adding an unrecognized parameter answers 200 with the same hits.@total "
            "as the request without it, so a misspelt parameter silently returns "
            "unfiltered results."
        ),
        raw=_unknown_param_raw,
        client=None,
        repeats=1,
    ),
]
