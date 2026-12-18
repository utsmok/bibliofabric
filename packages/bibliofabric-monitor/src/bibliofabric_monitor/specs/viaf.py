"""The VIAF conformance battery and targeted probes.

VIAF serves SRU search over ``/viaf/search`` and cluster lookups over
``/viaf/{id}``, both negotiated by ``Accept`` header; the battery sends
``Accept: application/xml`` and the battery runs under the SRU error
convention. VIAF does answer real SRU diagnostics for some error cases
(verified live 2026-12-06 for an unknown CQL index), so errors inside a
200 body count as protocol-native. Two documented cases still get no
diagnostics - malformed CQL and the empty query parameter - and the
targeted probes cover them as plain defects.
"""

import xml.etree.ElementTree as ET
from collections.abc import Iterator, Mapping

from bibliofabric.viaf import ViafClient, ViafSettings
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
    LOUD_REJECTION_STATUSES,
    ApiBattery,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Observation,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
    status_unobserved,
)
from bibliofabric_monitor.transport import RecordedResponse

SEARCH_URL = "https://viaf.org/viaf/search"
CLUSTER_URL = "https://viaf.org/viaf"
SUGGEST_URL = "https://viaf.org/viaf/AutoSuggest"
ACCEPT_XML = {"Accept": "application/xml"}
ACCEPT_JSON = {"Accept": "application/json"}

#: The SRU explain answer advertises maximumRecords 250, but the server
#: clamps the full cluster schema to 10 records.
DOCUMENTED_MAXIMUM_RECORDS = 250

#: A syntactically valid VIAF id that does not exist; confirmed live
#: 2026-12-06: the cluster route answers 404 with a text body.
MISSING_CLUSTER_ID = "999999999"

_TOLKIEN_QUERY = 'all "tolkien"'


#: The AutoSuggest list stops at 10 hits.
AUTOSUGGEST_CAP = 10

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _elements(root: ET.Element, name: str) -> Iterator[ET.Element]:
    return (element for element in root.iter() if _local(element.tag) == name)


def _first_text(root: ET.Element, name: str) -> str | None:
    for element in _elements(root, name):
        if element.text and element.text.strip():
            return element.text.strip()
    return None


def _sru_root(response: RecordedResponse) -> ET.Element | None:
    try:
        return ET.fromstring(response.text())
    except ET.ParseError:
        return None


def _count(response: RecordedResponse) -> int | None:
    """Count the SRU records on the page, not the reported total."""
    root = _sru_root(response)
    if root is None:
        return None
    return len(list(_elements(root, "record")))


def _ids(response: RecordedResponse) -> list[str]:
    root = _sru_root(response)
    if root is None:
        return []
    ids: list[str] = []
    for record in _elements(root, "record"):
        id_text = _first_text(record, "viafID") or _first_text(
            record, "recordIdentifier"
        )
        ids.append(id_text or "unknown")
    return ids


def _native_error(response: RecordedResponse) -> str | None:
    """Return the SRU diagnostic text when the answer carries diagnostics."""
    root = _sru_root(response)
    if root is None:
        return None
    parts: list[str] = []
    for diagnostic in _elements(root, "diagnostic"):
        message = _first_text(diagnostic, "message") or ""
        uri = _first_text(diagnostic, "uri") or ""
        details = _first_text(diagnostic, "details") or ""
        parts.append(uri or details or message)
    joined = "; ".join(part for part in parts if part)
    return joined or None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    root = _sru_root(response)
    if root is None:
        return False
    return _first_text(root, "nextRecordPosition") is not None


def _client(credentials: Mapping[str, str]) -> ViafClient:
    """Build a ViafClient from the host credentials (none are needed)."""
    return ViafClient(
        ViafSettings(_env_file=None), mailto=credentials.get("MONITOR_MAILTO")
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    """The client rejects unknown sort keys before sending."""
    async with _client(context.credentials) as client:
        page = await client.clusters.search(
            query=_TOLKIEN_QUERY, sort="bogus", page_size=5
        )
    return ClientObservation(count=len(page), note="clusters.search(sort=bogus)")


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client rejects a page size above the schema cap before sending."""
    async with _client(context.credentials) as client:
        page = await client.clusters.search(query=_TOLKIEN_QUERY, page_size=2500)
    return ClientObservation(count=len(page), note="clusters.search(page_size=2500)")


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        cluster = await client.clusters.get(MISSING_CLUSTER_ID)
    return ClientObservation(
        count=1,
        ids=[str(cluster.viaf_id)],
        note=f"clusters.get({MISSING_CLUSTER_ID})",
    )


async def _empty_query_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "viaf.empty-query-explain.raw",
        Req(
            url=SEARCH_URL,
            params={"query": "", "maximumRecords": "5"},
            headers=ACCEPT_XML,
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    root = _sru_root(outcome.response)
    root_name = _local(root.tag) if root is not None else None
    details = {"status": status, "root_element": root_name}
    if status == HTTP_OK:
        if root is None:
            return Observation(
                reproduced=None, details={**details, "problem": "unreadable_body"}
            )
        return Observation(reproduced=root_name == "explainResponse", details=details)
    if status in LOUD_REJECTION_STATUSES:
        # An empty query refused loudly does not answer an explainResponse.
        return Observation(reproduced=False, details=details)
    return Observation(reproduced=None, details=details)


async def _empty_query_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.clusters.search(query="", page_size=5)
    return ClientObservation(count=len(page), note="clusters.search('')")


async def _unknown_index_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "viaf.unknown-index-zero.raw",
        Req(
            url=SEARCH_URL,
            params={"query": 'bogusindex all "tolkien"', "maximumRecords": "5"},
            headers=ACCEPT_XML,
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    root = _sru_root(outcome.response)
    diagnostic = _native_error(outcome.response)
    total_text = _first_text(root, "numberOfRecords") if root is not None else None
    total = int(total_text) if total_text and total_text.isdigit() else None
    if (
        status != HTTP_OK
        or root is None
        or _local(root.tag) != "searchRetrieveResponse"
    ):
        return Observation(reproduced=None, details={"status": status})
    # The API now follows the SRU standard for an unknown index: the
    # documented zero-records-without-error defect no longer reproduces.
    if diagnostic is None and total is None:
        return Observation(
            reproduced=None, details={"status": status, "problem": "unreadable_total"}
        )
    reproduced = False if diagnostic is not None else total == 0
    return Observation(
        reproduced=reproduced,
        details={
            "status": status,
            "count": total,
            "numberOfRecords": total,
            "diagnostic": diagnostic,
        },
    )


async def _unknown_index_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.clusters.search(
            query='bogusindex all "tolkien"', page_size=5
        )
    return ClientObservation(count=len(page), note="clusters.search(bogusindex)")


async def _malformed_cql_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "viaf.malformed-cql-silent.raw",
        Req(
            url=SEARCH_URL,
            params={
                "query": 'cql.any all "tolkien)) (("',
                "maximumRecords": "5",
            },
            headers=ACCEPT_XML,
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    root = _sru_root(outcome.response)
    diagnostic = _native_error(outcome.response)
    total_text = _first_text(root, "numberOfRecords") if root is not None else None
    total = int(total_text) if total_text and total_text.isdigit() else None
    details = {
        "status": status,
        "count": total,
        "numberOfRecords": total,
        "diagnostic": diagnostic,
    }
    if status in LOUD_REJECTION_STATUSES:
        # Malformed CQL refused loudly is not a silent zero-records answer.
        return Observation(reproduced=False, details=details)
    if status_unobserved(status):
        return Observation(reproduced=None, details=details)
    if root is None or _local(root.tag) != "searchRetrieveResponse":
        # Without the SRU envelope the zero-records contract is unreadable.
        return Observation(
            reproduced=None, details={**details, "problem": "unreadable_body"}
        )
    if diagnostic is None and total is None:
        return Observation(
            reproduced=None, details={**details, "problem": "unreadable_total"}
        )
    reproduced = diagnostic is None and total == 0
    return Observation(reproduced=reproduced, details=details)


async def _malformed_cql_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.clusters.search(
            query='cql.any all "tolkien)) (("((', page_size=5
        )
    return ClientObservation(count=len(page), note="clusters.search(malformed CQL)")


async def _quoted_vs_bare_raw(context: ProbeContext) -> Observation:
    quoted = await context.client.send(
        "viaf.quoted-vs-bare.quoted",
        Req(
            url=SEARCH_URL,
            params={"query": 'cql.any all "Jane Austen"', "maximumRecords": "5"},
            headers=ACCEPT_XML,
        ),
    )
    bare = await context.client.send(
        "viaf.quoted-vs-bare.bare",
        Req(
            url=SEARCH_URL,
            params={"query": "cql.any all Jane Austen", "maximumRecords": "5"},
            headers=ACCEPT_XML,
        ),
    )
    if quoted.response is None or bare.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})

    def _read(outcome) -> tuple[int, str | None, list[str]]:
        root = _sru_root(outcome.response)
        diagnostic = _native_error(outcome.response)
        total_text = _first_text(root, "numberOfRecords") if root is not None else None
        total = int(total_text) if total_text and total_text.isdigit() else None
        ids = _ids(outcome.response)
        return total if total is not None else -1, diagnostic, ids

    def _observable(outcome) -> bool:
        """True when a leg answers 200 with a readable SRU record count."""
        if outcome.response.status_code != HTTP_OK:
            return False
        root = _sru_root(outcome.response)
        total_text = _first_text(root, "numberOfRecords") if root is not None else None
        return total_text is not None and total_text.isdigit()

    quoted_total, quoted_diagnostic, quoted_ids = _read(quoted)
    bare_total, bare_diagnostic, bare_ids = _read(bare)
    if not _observable(quoted) or not _observable(bare):
        return Observation(
            reproduced=None,
            details={
                "quoted_status": quoted.response.status_code,
                "bare_status": bare.response.status_code,
                "problem": "unobservable_leg",
            },
        )
    both_silent = quoted_diagnostic is None and bare_diagnostic is None
    differs = quoted_total != bare_total or set(quoted_ids) != set(bare_ids)
    return Observation(
        reproduced=bool(both_silent and differs),
        details={
            "quoted_status": quoted.response.status_code,
            "quoted_total": quoted_total,
            "quoted_diagnostic": quoted_diagnostic,
            "bare_status": bare.response.status_code,
            "bare_total": bare_total,
            "bare_diagnostic": bare_diagnostic,
            "count": bare_total,
        },
    )


async def _autosuggest_prefix_raw(context: ProbeContext) -> Observation:
    inverted = await context.client.send(
        "viaf.autosuggest-prefix.inverted",
        Req(url=SUGGEST_URL, params={"query": "Austen, Jane"}, headers=ACCEPT_JSON),
    )
    plain = await context.client.send(
        "viaf.autosuggest-prefix.plain",
        Req(url=SUGGEST_URL, params={"query": "austen"}, headers=ACCEPT_JSON),
    )
    if inverted.response is None or plain.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})

    def _hits(outcome) -> int:
        try:
            body = outcome.response.json()
        except ValueError:
            return -1
        result = body.get("result") if isinstance(body, dict) else None
        return len(result) if isinstance(result, list) else 0

    inverted_hits = _hits(inverted)
    plain_hits = _hits(plain)
    return Observation(
        reproduced=inverted_hits == 0 and plain_hits > 0,
        details={
            "inverted_status": inverted.response.status_code,
            "inverted_hits": inverted_hits,
            "plain_status": plain.response.status_code,
            "plain_hits": plain_hits,
            "count": plain_hits,
        },
    )


async def _autosuggest_cap_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "viaf.autosuggest-cap.raw",
        Req(url=SUGGEST_URL, params={"query": "austen"}, headers=ACCEPT_JSON),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    try:
        body = outcome.response.json()
    except ValueError:
        return Observation(
            reproduced=None, details={"status": status, "problem": "non_json_body"}
        )
    result = body.get("result") if isinstance(body, dict) else None
    entries = result if isinstance(result, list) else []
    paging_keys = [
        key
        for key in body
        if isinstance(key, str)
        and any(word in key.lower() for word in ("total", "next", "offset", "page"))
    ]
    reproduced = (
        status == HTTP_OK
        and isinstance(result, list)
        and len(entries) >= AUTOSUGGEST_CAP
        and not paging_keys
    )
    return Observation(
        reproduced=reproduced,
        details={
            "status": status,
            "entries": len(entries),
            "top_level_keys": sorted(str(key) for key in body),
            "count": len(entries),
        },
    )


async def _autosuggest_cap_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        suggestions = await client.suggest.clusters("austen")
    return ClientObservation(count=len(suggestions), note="suggest.clusters(austen)")


BATTERY = ApiBattery(
    api="viaf",
    error_convention=ErrorConvention.SRU,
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
                params={
                    "query": _TOLKIEN_QUERY,
                    "maximumRecords": "5",
                    "sortKey": "bogus",
                },
                headers=ACCEPT_XML,
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL,
                    params={"query": _TOLKIEN_QUERY, "maximumRecords": "5"},
                    headers=ACCEPT_XML,
                )
            },
            notes="sortKey is an enum-typed parameter that only accepts "
            "holdingscount; invalid values either draw an SRU diagnostic or "
            "fall back silently.",
            client_call=_p1_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=SEARCH_URL,
                params={
                    "query": _TOLKIEN_QUERY,
                    "maximumRecords": "5",
                    "sortKei": "holdingscount",
                },
                headers=ACCEPT_XML,
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL,
                    params={"query": _TOLKIEN_QUERY, "maximumRecords": "5"},
                    headers=ACCEPT_XML,
                ),
                "filtered": Req(
                    url=SEARCH_URL,
                    params={
                        "query": _TOLKIEN_QUERY,
                        "maximumRecords": "5",
                        "sortKey": "holdingscount",
                    },
                    headers=ACCEPT_XML,
                ),
            },
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=SEARCH_URL,
                params={"query": _TOLKIEN_QUERY, "maximumRecords": "2500"},
                headers=ACCEPT_XML,
            ),
            requested_size=2500,
            documented_max=DOCUMENTED_MAXIMUM_RECORDS,
            notes="The explain answer advertises maximumRecords 250, but "
            "the server clamps the full cluster schema to 10 records; the "
            "nextRecordPosition member still discloses continuation.",
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=SEARCH_URL,
                params={"query": _TOLKIEN_QUERY, "startRecord": "10000"},
                headers=ACCEPT_XML,
            ),
            na_reason="The SRU explain answer documents no result window; "
            "VIAF caps the page size only, so no documented window exists "
            "to page past.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{CLUSTER_URL}/{MISSING_CLUSTER_ID}", headers=ACCEPT_XML),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes=MISSING_CLUSTER_ID
            + " confirmed nonexistent live on 2026-12-06: the cluster route "
            "answers 404 with a text body.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=SEARCH_URL,
                params={"query": _TOLKIEN_QUERY, "maximumRecords": "1"},
                headers=ACCEPT_XML,
            ),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="viaf.empty-query-explain",
        api="viaf",
        item_ids=["viaf-04"],
        description="An empty query parameter answers the SRU "
        "explainResponse document instead of an error or a search answer.",
        expected_upstream_defect="HTTP 200 whose root element is "
        "explainResponse, with no search answer and no diagnostics.",
        raw=_empty_query_raw,
        client=_empty_query_client,
        expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
    ),
    TargetedProbe(
        probe_id="viaf.unknown-index-zero",
        api="viaf",
        item_ids=["viaf-06"],
        description="An unknown CQL index was documented to answer "
        "numberOfRecords 0 without an error; live on 2026-12-06 the route "
        "answers a real SRU diagnostics element instead, which the coders "
        "flagged for conversion to a protocol-native item.",
        expected_upstream_defect="numberOfRecords 0 with no SRU diagnostics "
        "for an unknown index.",
        raw=_unknown_index_raw,
        client=_unknown_index_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="viaf.malformed-cql-silent",
        api="viaf",
        item_ids=["viaf-07"],
        description="A malformed CQL query falls back silently to "
        "serverChoice and answers numberOfRecords 0 with no SRU "
        "diagnostics element.",
        expected_upstream_defect="HTTP 200, numberOfRecords 0, no "
        "diagnostics for a malformed query.",
        raw=_malformed_cql_raw,
        client=_malformed_cql_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="viaf.quoted-vs-bare",
        api="viaf",
        item_ids=["viaf-08"],
        description="A quoted CQL phrase and the unquoted spelling of the "
        "same name reach different match sets with no signal.",
        expected_upstream_defect="Quoted and unquoted spellings silently "
        "answer different record sets.",
        raw=_quoted_vs_bare_raw,
        client=None,
    ),
    TargetedProbe(
        probe_id="viaf.autosuggest-prefix",
        api="viaf",
        item_ids=["viaf-10"],
        description="AutoSuggest prefix-matches the leading words of a "
        "display form: 'Austen, Jane' matched the record live on "
        "2026-12-06, so the documented zero-hit claim did not reproduce.",
        expected_upstream_defect="Inverted name forms answer zero hits "
        "while the leading-word form matches.",
        raw=_autosuggest_prefix_raw,
        client=None,
    ),
    TargetedProbe(
        probe_id="viaf.autosuggest-cap",
        api="viaf",
        item_ids=["viaf-11"],
        description="The AutoSuggest answer carries no total and no paging "
        "members and stops at 10 hits.",
        expected_upstream_defect="A hard 10-hit cap with no way to reach "
        "further matches.",
        raw=_autosuggest_cap_raw,
        client=_autosuggest_cap_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
]
