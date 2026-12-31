"""The OpenCitations Index API conformance battery and targeted probes."""

from collections.abc import Mapping
from typing import Any

from bibliofabric.opencitations import OpenCitationsClient
from bibliofabric.opencitations.config import OpenCitationsSettings
from bibliofabric_monitor.classify import ClientOutcome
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

BASE_URL = "https://api.opencitations.net/index/v2"

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200

#: A DOI with citations, used for the filter and multi-id probes.
DOI_A = "doi:10.1038/nature12373"
#: The Meta-documentation separator that the Index API does not support.
META_SEPARATOR = "__"


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    """Send optional ``OPENCITATIONS_ACCESS_TOKEN`` in the ``authorization`` header."""
    token = credentials.get("OPENCITATIONS_ACCESS_TOKEN")
    return AuthResult(headers={"authorization": token}) if token else None


def _rows(response: RecordedResponse) -> list[Any]:
    try:
        body = response.json()
    except ValueError:
        return []
    return body if isinstance(body, list) else []


def _count(response: RecordedResponse) -> int | None:
    rows = _rows(response)
    if len(rows) == 1 and isinstance(rows[0], dict) and "count" in rows[0]:
        value = rows[0]["count"]
        return int(value) if isinstance(value, str) and value.isdigit() else None
    return len(rows)


def _ids(response: RecordedResponse) -> list[str]:
    return [str(row.get("oci")) for row in _rows(response) if isinstance(row, dict)]


def _native_error(response: RecordedResponse) -> None:  # noqa: RET501 - extractor contract needs a callable
    """OpenCitations reports errors by status (400/422, text/plain)."""
    return


def _echoed_page_size(response: RecordedResponse) -> None:  # noqa: RET501 - extractor contract needs a callable
    return None


def _has_next_link(response: RecordedResponse) -> bool:  # noqa: ARG001
    return False


def _client(credentials: Mapping[str, str]) -> OpenCitationsClient:
    token = credentials.get("OPENCITATIONS_ACCESS_TOKEN")
    return OpenCitationsClient(
        OpenCitationsSettings(_env_file=None),
        access_token=token or None,
    )


async def _citations_page(
    context: ProbeContext, note: str, **kwargs: Any
) -> ClientObservation:
    async with _client(context.credentials) as client:
        rows = await client.index.citations(DOI_A, **kwargs)
    return ClientObservation(count=len(rows), note=note)


async def _p1_client(context: ProbeContext) -> ClientObservation:
    return await _citations_page(
        context,
        "index.citations(doi:A, filters='creation:>notadate')",
        filters="creation:>notadate",
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        count = await client.index.citation_count("doi:10.9999/zzzz-nonexistent")
    return ClientObservation(
        count=count, note="index.citation_count('doi:10.9999/zzzz-nonexistent')"
    )


BATTERY = ApiBattery(
    api="opencitations",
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
                url=f"{BASE_URL}/citations/{DOI_A}",
                params={"filter": "creation:>notadate"},
            ),
            baselines={"unfiltered": Req(url=f"{BASE_URL}/citations/{DOI_A}")},
            client_call=_p1_client,
            notes="Invalid value for a typed row filter (creation is a date); live "
            "answers 422 with a plain-text reason.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=f"{BASE_URL}/citations/{DOI_A}",
                params={"requrire": "creation"},
            ),
            baselines={"unfiltered": Req(url=f"{BASE_URL}/citations/{DOI_A}")},
            client_call=None,
            notes="Typo of the real require parameter key; live answers 200 with the "
            "full row list, so the misspelt key is ignored.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=f"{BASE_URL}/citations/{DOI_A}"),
            na_reason="the Index API pages nothing and takes no page-size parameter; "
            "every answer is the complete result list",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=f"{BASE_URL}/citations/{DOI_A}"),
            na_reason="no paging exists, so there is no window to page past",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{BASE_URL}/citation-count/doi:10.9999/zzzz-nonexistent"),
            client_call=_p5_client,
            notes="Syntactically valid unassigned DOI on a by-id route; the "
            "documented answer is 200 with [] or [{count: 0}].",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=f"{BASE_URL}/citation-count/{DOI_A}"),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)


async def _www_wrong_service_raw(context: ProbeContext) -> Observation:
    details: dict[str, Any] = {}
    statuses: dict[str, int | None] = {}
    keys: dict[str, frozenset[str] | None] = {}
    for label, url in (
        (
            "www",
            f"https://www.opencitations.net/index/api/v2/citations/{DOI_A}",
        ),
        (
            "canonical",
            f"https://api.opencitations.net/index/v2/citations/{DOI_A}",
        ),
    ):
        outcome = await context.client.send(
            f"opencitations.www-index-v2.raw.{label}", Req(url=url)
        )
        if outcome.response is None:
            details["problem"] = outcome.problem or "transport_error"
            return Observation(reproduced=None, details=details)
        statuses[label] = outcome.response.status_code
        rows = _rows(outcome.response)
        keys[label] = frozenset(rows[0]) if rows and isinstance(rows[0], dict) else None
    details["statuses"] = statuses
    details["www_fields"] = sorted(keys["www"] or [])
    details["canonical_fields"] = sorted(keys["canonical"] or [])
    if any(status != HTTP_OK for status in statuses.values()):
        details["problem"] = "unobservable_status"
        return Observation(reproduced=None, details=details)
    if keys["www"] is None or keys["canonical"] is None:
        details["problem"] = "unreadable_rows"
        return Observation(reproduced=None, details=details)
    same_shape = keys["www"] == keys["canonical"]
    details["field_sets_equal"] = same_shape
    return Observation(reproduced=not same_shape, details=details)


async def _multi_id_raw(context: ProbeContext) -> Observation:
    details: dict[str, Any] = {}
    counts: dict[str, int | None] = {}
    statuses: dict[str, int] = {}
    cases = (
        (
            "multi",
            f"{BASE_URL}/citations/doi:10.1038/nature12373__doi:10.1108/jd-12-2013-0166",
        ),
        ("single_a", f"{BASE_URL}/citations/{DOI_A}"),
        ("single_b", f"{BASE_URL}/citations/doi:10.1108/jd-12-2013-0166"),
    )
    for label, url in cases:
        outcome = await context.client.send(
            f"opencitations.index-multi-id.raw.{label}", Req(url=url)
        )
        if outcome.response is None:
            details["problem"] = outcome.problem or "transport_error"
            return Observation(reproduced=None, details=details)
        counts[label] = _count(outcome.response)
        statuses[label] = outcome.response.status_code
    details["counts"] = counts
    details["statuses"] = statuses
    multi_status = statuses.get("multi")
    if any(status != HTTP_OK for label, status in statuses.items() if label != "multi"):
        details["problem"] = "unobservable_control"
        return Observation(reproduced=None, details=details)
    if multi_status != HTTP_OK:
        if multi_status in LOUD_REJECTION_STATUSES:
            # A loud rejection of the compound id is not silence.
            return Observation(reproduced=False, details=details)
        details["problem"] = f"http_{multi_status}_multi"
        return Observation(reproduced=None, details=details)
    multi_count = counts.get("multi")
    single_a = counts.get("single_a")
    single_b = counts.get("single_b")
    if multi_count is None:
        details["problem"] = "unreadable_count_multi"
        return Observation(reproduced=None, details=details)
    if single_a is None or single_b is None:
        details["problem"] = "unreadable_count_single"
        return Observation(reproduced=None, details=details)
    details["count"] = multi_count
    return Observation(
        reproduced=multi_count == 0 and single_a > 0 and single_b > 0,
        details=details,
    )


async def _multi_id_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        rows = await client.index.citations(
            "doi:10.1038/nature12373__doi:10.1108/jd-12-2013-0166"
        )
    return ClientObservation(
        count=len(rows),
        returned_silent=len(rows) == 0,
        note="index.citations(multi-id form)",
    )


TARGETED = [
    TargetedProbe(
        probe_id="opencitations.www-index-v2-wrong-service",
        api="opencitations",
        item_ids=["opencitations-03"],
        description=(
            "The Retrieval API routes under opencitations.net/index/api/v2/... answer "
            "200 on the www host but are a different, undocumented service."
        ),
        expected_upstream_defect=(
            "The same path pattern answers 200 on both hosts with different row field "
            "sets, so consumers store wrong-service data as Index data."
        ),
        raw=_www_wrong_service_raw,
        client=None,
        repeats=1,
    ),
    TargetedProbe(
        probe_id="opencitations.index-multi-id-empty",
        api="opencitations",
        item_ids=["opencitations-08"],
        description=(
            "The Index multi-id form citations/doi:A__doi:B answers [] even though "
            "both ids have citations; the separator is a Meta-only feature."
        ),
        expected_upstream_defect=(
            "The multi-id lookup answers 200 with [] while both single-id calls "
            "answer non-empty lists."
        ),
        raw=_multi_id_raw,
        client=_multi_id_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
]
