"""The MeSH RDF API conformance battery and targeted probes.

The battery mixes the lookup routes, the per-id record routes, and the
SPARQL endpoint: MeSH has no paged search, so P3 exercises the SPARQL
row limit and P1/P2 the typed lookup parameters. SPARQL endpoints are
not protocol-native for errors under this contract, so the battery runs
under HTTP_STATUS; a malformed query answers 500 anyway and would only
classify as inconclusive.
"""

import re
from collections.abc import Mapping

from bibliofabric.mesh import MeshClient, MeshSettings
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
    ApiBattery,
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

BASE_URL = "https://id.nlm.nih.gov/mesh"
SPARQL_URL = f"{BASE_URL}/sparql"

#: SPARQL SELECT answers at most 1000 rows per request.
DOCUMENTED_SPARQL_LIMIT_MAX = 1000

#: Retired qualifier id; confirmed live 2026-12-06: /Q000006.json answers
#: 200 with the empty JSON-LD document.
MISSING_ID = "Q000006"

#: The descriptor class IRI as the SPARQL store holds it: the resource URIs
#: in the store use the plain http scheme (the record routes serve http
#: IRIs too), so an https IRI in the query matches nothing.
DESCRIPTOR_CLASS = "http://id.nlm.nih.gov/mesh/vocab#TopicalDescriptor"

#: Subject URIs of the yearly copies carry the MeSH year as a path segment.
_YEAR_SEGMENT = re.compile(r"/mesh/\d{4}/")

_DESCRIPTORS_QUERY = f"SELECT ?d WHERE {{ ?d a <{DESCRIPTOR_CLASS}> }}"

_CONSTRUCT_QUERY = "CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o } LIMIT 20000"


#: Ordinary-success status for descriptive checks.
HTTP_OK = 200
#: The mesh-08 triple cap window: the endpoint cuts CONSTRUCT answers at
#: 10000 triples, so a count inside this band reproduces the cap.
TRIPLES_CAP_LOW = 9900
TRIPLES_CAP_HIGH = 10100


def _json(response: RecordedResponse) -> object:
    try:
        return response.json()
    except ValueError:
        return None


def _bindings(response: RecordedResponse) -> list[dict]:
    body = _json(response)
    if isinstance(body, dict) and isinstance(body.get("results"), dict):
        rows = body["results"].get("bindings")
        if isinstance(rows, list):
            return [row for row in rows if isinstance(row, dict)]
    return []


def _hits(response: RecordedResponse) -> list[object]:
    body = _json(response)
    if isinstance(body, list):
        return body
    return []


def _count(response: RecordedResponse) -> int | None:
    body = _json(response)
    if isinstance(body, dict) and isinstance(body.get("results"), dict):
        rows = body["results"].get("bindings")
        return len(rows) if isinstance(rows, list) else None
    if isinstance(body, list):
        return len(body)
    if isinstance(body, dict):
        # A JSON-LD record route answer: the empty document is {} and a
        # present record carries one item.
        return 0 if not body else 1
    return None


def _first_bound_value(row: dict) -> str | None:
    for value in row.values():
        if isinstance(value, dict) and value.get("value") is not None:
            return str(value["value"])
    return None


def _ids(response: RecordedResponse) -> list[str]:
    bindings = _bindings(response)
    if bindings:
        values = [value for value in map(_first_bound_value, bindings) if value]
        return values or [str(index) for index in range(len(bindings))]
    hits = _hits(response)
    if hits:
        ids = [
            str(hit.get("resource"))
            for hit in hits
            if isinstance(hit, dict) and hit.get("resource") is not None
        ]
        return ids or [str(index) for index in range(len(hits))]
    body = _json(response)
    if isinstance(body, dict) and body.get("@id") is not None:
        return [str(body["@id"])]
    return []


def _native_error(response: RecordedResponse) -> str | None:
    body = _json(response)
    if isinstance(body, dict) and body.get("error") is not None:
        return str(body["error"])
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> MeshClient:
    """Build a MeshClient from the host credentials (none are needed)."""
    return MeshClient(
        MeshSettings(_env_file=None), mailto=credentials.get("MONITOR_MAILTO")
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    """The client rejects a limit outside 1 to 50 before sending."""
    async with _client(context.credentials) as client:
        hits = await client.lookup.descriptors("asthma", limit=500)
    return ClientObservation(count=len(hits), note="lookup.descriptors(limit=500)")


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client rejects a SPARQL limit above 1000 before sending."""
    async with _client(context.credentials) as client:
        result = await client.sparql.query(_DESCRIPTORS_QUERY, limit=10000)
    return ClientObservation(count=len(result.rows()), note="sparql.query(limit=10000)")


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.records.get(MISSING_ID)
    return ClientObservation(
        count=1, ids=[str(record.resource)], note=f"records.get({MISSING_ID})"
    )


async def _lookup_descriptors(context: ProbeContext, limit: str) -> int:
    outcome = await context.client.send(
        "mesh.lookup.descriptors",
        Req(
            url=f"{BASE_URL}/lookup/descriptor",
            params={"label": "asthma", "limit": limit},
        ),
    )
    if outcome.response is None:
        return -1
    hits = _hits(outcome.response)
    return len(hits)


async def _empty_record_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "mesh.empty-record-200.raw",
        Req(url=f"{BASE_URL}/{MISSING_ID}.json"),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    body = _json(outcome.response)
    empty = isinstance(body, dict) and not body
    return Observation(
        reproduced=status == HTTP_OK and empty,
        details={"status": status, "empty_document": empty},
    )


async def _empty_record_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.records.get(MISSING_ID)
    return ClientObservation(
        count=1, ids=[str(record.resource)], note=f"records.get({MISSING_ID})"
    )


async def _year_graphs_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "mesh.sparql-year-graphs.raw",
        Req(
            url=SPARQL_URL,
            params={
                "query": _DESCRIPTORS_QUERY,
                "limit": "5",
                "year": "current",
                "format": "JSON",
            },
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    rows = [_first_bound_value(row) for row in _bindings(response=outcome.response)]
    subjects = [value for value in rows if value]
    versioned = [value for value in subjects if value and _YEAR_SEGMENT.search(value)]
    return Observation(
        reproduced=status == HTTP_OK and bool(versioned),
        details={
            "status": status,
            "subjects": subjects,
            "count": len(subjects),
            "year_segment_count": len(versioned),
        },
    )


async def _year_graphs_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        result = await client.sparql.query(_DESCRIPTORS_QUERY, limit=5, year="current")
    rows = result.rows()
    return ClientObservation(
        count=len(rows),
        note="sparql.query(descriptor class, year=current)",
    )


def _count_turtle_triples(text: str) -> int:
    """Count triples in a flat turtle serialization (no blank nodes)."""
    return text.count(" ;") + text.count(" .")


async def _construct_cap_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "mesh.construct-triple-cap.raw",
        Req(
            url=SPARQL_URL,
            params={"query": _CONSTRUCT_QUERY, "format": "TURTLE"},
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    triples = (
        _count_turtle_triples(outcome.response.text()) if status == HTTP_OK else None
    )
    if triples is None:
        reproduced = None
    elif TRIPLES_CAP_LOW <= triples <= TRIPLES_CAP_HIGH:
        reproduced = True
    elif triples >= 2 * TRIPLES_CAP_HIGH:
        reproduced = False
    else:
        reproduced = None
    return Observation(
        reproduced=reproduced,
        details={
            "status": status,
            "count": triples,
            "triple_count": triples,
            "requested_limit": 20000,
        },
    )


async def _construct_cap_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        text = await client.sparql.query_text(_CONSTRUCT_QUERY, output_format="TURTLE")
    triples = _count_turtle_triples(text)
    return ClientObservation(count=triples, note="sparql.query_text(CONSTRUCT)")


async def _intermittent_raw(context: ProbeContext) -> Observation:
    defects: list[str] = []
    sizes: list[int] = []
    clean_count: int | None = None
    for index in range(10):
        outcome = await context.client.send(
            "mesh.intermittent-empty-200.raw",
            Req(
                url=f"{BASE_URL}/lookup/descriptor",
                params={"label": "asthma", "limit": "5"},
            ),
        )
        if outcome.response is None:
            defects.append(f"attempt_{index}_transport_{outcome.problem}")
            continue
        status = outcome.response.status_code
        size = len(outcome.response.body)
        sizes.append(size)
        if status == HTTP_OK and size == 0:
            defects.append(f"attempt_{index}_zero_byte_200")
            continue
        body = _json(outcome.response)
        if status == HTTP_OK and not isinstance(body, list):
            defects.append(f"attempt_{index}_non_array_body")
            continue
        if status == HTTP_OK and isinstance(body, list) and not body:
            defects.append(f"attempt_{index}_empty_list")
            continue
        clean_count = len(body) if isinstance(body, list) else clean_count
    if defects:
        reproduced: bool | None = True
    elif sizes:
        reproduced = None if clean_count is None else False
    else:
        reproduced = None
    return Observation(
        reproduced=reproduced,
        details={
            "attempts": len(sizes) + len(defects),
            "sizes": sizes,
            "count": clean_count,
            "defects": defects,
        },
    )


async def _intermittent_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        hits = await client.lookup.descriptors("asthma", limit=5)
    return ClientObservation(count=len(hits), note="lookup.descriptors(asthma)")


BATTERY = ApiBattery(
    api="mesh",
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
                url=f"{BASE_URL}/lookup/descriptor",
                params={"label": "asthma", "limit": "abc"},
            ),
            baselines={
                "unfiltered": Req(
                    url=f"{BASE_URL}/lookup/descriptor",
                    params={"label": "asthma", "limit": "5"},
                )
            },
            notes="limit is a number parameter documented 1 to 50; invalid "
            "values answer 400 with a structured error.",
            client_call=_p1_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=f"{BASE_URL}/lookup/descriptor",
                params={"labal": "asthma", "limit": "5"},
            ),
            baselines={
                "unfiltered": Req(
                    url=f"{BASE_URL}/lookup/descriptor",
                    params={"label": "asthma", "limit": "5"},
                ),
                "filtered": Req(
                    url=f"{BASE_URL}/lookup/descriptor",
                    params={"label": "asthma", "limit": "5"},
                ),
            },
            notes="The misspelled label key is ignored; the route then "
            "misses its required parameter and answers 400.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=SPARQL_URL,
                params={
                    "query": _DESCRIPTORS_QUERY,
                    "limit": "10000",
                    "format": "JSON",
                },
            ),
            requested_size=10000,
            documented_max=DOCUMENTED_SPARQL_LIMIT_MAX,
            notes="The class match spans every yearly graph, so the total "
            "exceeds 10000 rows; the endpoint caps the answer at 1000 rows "
            "with no marker.",
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=SPARQL_URL, params={"query": _DESCRIPTORS_QUERY}),
            na_reason="MeSH documents no result window: the SPARQL offset "
            "has no endpoint cap and the lookup and record routes are "
            "unpaged.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{BASE_URL}/{MISSING_ID}.json"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes=MISSING_ID
            + " (retired qualifier) confirmed live on 2026-12-06: the route "
            "answers 200 with the empty JSON-LD document.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=f"{BASE_URL}/lookup/descriptor",
                params={"label": "asthma", "limit": "1"},
            ),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="mesh.empty-record-200",
        api="mesh",
        item_ids=["mesh-01"],
        description="The record route answers 200 with the empty JSON-LD "
        "document for a retired qualifier id.",
        expected_upstream_defect="Absence is answered with 200 and {} on "
        "both GET and HEAD, so neither status nor HEAD signals it.",
        raw=_empty_record_raw,
        client=_empty_record_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
    TargetedProbe(
        probe_id="mesh.sparql-year-graphs",
        api="mesh",
        item_ids=["mesh-02"],
        description="A descriptor class SELECT with year=current still "
        "returns first rows whose subject URIs carry a /mesh/<year>/ "
        "segment.",
        expected_upstream_defect="year=current does not prune the yearly "
        "copies; consumers read 2015-vintage records as current.",
        raw=_year_graphs_raw,
        client=_year_graphs_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="mesh.construct-triple-cap",
        api="mesh",
        item_ids=["mesh-08"],
        description="A whole-store CONSTRUCT query answers at most 10000 "
        "triples and ignores the LIMIT of 20000, with no marker of the "
        "cut.",
        expected_upstream_defect="Silent triple cap on CONSTRUCT answers.",
        raw=_construct_cap_raw,
        client=_construct_cap_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="mesh.intermittent-empty-200",
        api="mesh",
        item_ids=["mesh-09"],
        description="Under repeated identical lookup requests the service "
        "intermittently answers 200 with a zero-byte body or an empty "
        "array.",
        expected_upstream_defect="Intermittent zero-byte or empty 200 "
        "answers that break parsing or store empty results.",
        raw=_intermittent_raw,
        client=_intermittent_client,
        repeats=3,
    ),
]
