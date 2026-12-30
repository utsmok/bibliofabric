"""The EBI Ontology Lookup Service 4 (OLS4) conformance battery and targeted probes.

The battery runs on the Solr-backed ``/api/search`` route (P1 to P4 and P6)
and the single-term route ``/api/ontologies/{ontology}/terms/{iri}`` (P5).
OLS4 reports errors via HTTP status, so the convention is HTTP_STATUS. No
credentials are required. Ontologies carry mixed licenses, so body excerpts
stay off.
"""

from collections.abc import Mapping
from urllib.parse import quote

from bibliofabric.ols import OLS_API_BASE_URL, OlsClient, OlsSettings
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
    status_unobserved,
)
from bibliofabric_monitor.transport import RecordedResponse

SEARCH_URL = f"{OLS_API_BASE_URL}/api/search"
EFO_TERMS_URL = f"{OLS_API_BASE_URL}/api/ontologies/efo/terms"

#: Maximum rows per call declared by OLS_DIALECT.
DOCUMENTED_ROWS_MAX = 500
#: Deep-offset probe window for Solr start paging.
SEARCH_WINDOW = 10_000

#: Known EFO term IRI verified live on 2026-12-15.
KNOWN_EFO_IRI = "http://www.ebi.ac.uk/efo/EFO_1001503"
#: Syntactically valid EFO term IRI that does not exist.
MISSING_EFO_IRI = "http://www.ebi.ac.uk/efo/EFO_999999999"

HTTP_OK = 200
HTTP_BAD_REQUEST = 400


def _json(response: RecordedResponse) -> object:
    try:
        return response.json()
    except ValueError:
        return None


def _solr_response(response: RecordedResponse) -> dict:
    body = _json(response)
    if isinstance(body, dict) and isinstance(body.get("response"), dict):
        return body["response"]
    return {}


def _count(response: RecordedResponse) -> int | None:
    solr = _solr_response(response)
    found = solr.get("numFound")
    return found if isinstance(found, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    docs = _solr_response(response).get("docs", [])
    if not isinstance(docs, list):
        return []
    return [
        str(doc["iri"])
        for doc in docs
        if isinstance(doc, dict) and doc.get("iri") is not None
    ]


def _native_error(response: RecordedResponse) -> str | None:
    """OLS4 signals errors by HTTP status."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    body = _json(response)
    if not isinstance(body, dict):
        return None
    header = body.get("responseHeader")
    if not isinstance(header, dict):
        return None
    params = header.get("params")
    if not isinstance(params, dict):
        return None
    rows = params.get("rows")
    if isinstance(rows, int):
        return rows
    if isinstance(rows, str) and rows.isdigit():
        return int(rows)
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> OlsClient:
    """Build an OlsClient from host credentials (none needed)."""
    return OlsClient(
        OlsSettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


def _single_encoded(iri: str) -> str:
    return quote(iri, safe="")


def _double_encoded(iri: str) -> str:
    return quote(quote(iri, safe=""), safe="")


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """The client maps the 404 of a nonexistent term IRI to NotFoundError."""
    async with _client(context.credentials) as client:
        term = await client.terms.get("efo", MISSING_EFO_IRI)
    return ClientObservation(
        count=1,
        ids=[term.iri] if term.iri else [],
        note=f"terms.get('efo', {MISSING_EFO_IRI!r})",
    )


async def _double_encoded_iri_raw(context: ProbeContext) -> Observation:
    """Single-encoded IRI answers HTTP 400 (Tomcat), double-encoded answers 200."""
    single = await context.client.send(
        "ols.double-encoded-iri.single",
        Req(url=f"{EFO_TERMS_URL}/{_single_encoded(KNOWN_EFO_IRI)}"),
    )
    doubled = await context.client.send(
        "ols.double-encoded-iri.double",
        Req(url=f"{EFO_TERMS_URL}/{_double_encoded(KNOWN_EFO_IRI)}"),
    )
    if single.response is None or doubled.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    single_status = single.response.status_code
    double_status = doubled.response.status_code
    if double_status != HTTP_OK or status_unobserved(single_status):
        return Observation(
            reproduced=None,
            details={"single_status": single_status, "double_status": double_status},
        )
    return Observation(
        reproduced=single_status == HTTP_BAD_REQUEST and double_status == HTTP_OK,
        details={"single_status": single_status, "double_status": double_status},
    )


async def _double_encoded_iri_client(context: ProbeContext) -> ClientObservation:
    """The client double-encodes the IRI automatically and returns the term."""
    async with _client(context.credentials) as client:
        term = await client.terms.get("efo", KNOWN_EFO_IRI)
    return ClientObservation(
        count=1,
        ids=[term.iri] if term.iri else [],
        returned_silent=False,
        note=f"terms.get('efo', {KNOWN_EFO_IRI!r})",
    )


async def _short_form_iri_raw(context: ProbeContext) -> Observation:
    """A bare short form (EFO_1001503) is rejected by the per-ontology term route."""
    outcome = await context.client.send(
        "ols.short-form-iri-guard.raw",
        Req(url=f"{EFO_TERMS_URL}/EFO_1001503"),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    if status_unobserved(status):
        return Observation(reproduced=None, details={"status": status})
    return Observation(
        reproduced=status in (400, 404),
        details={"status": status},
    )


async def _short_form_iri_client(context: ProbeContext) -> ClientObservation:
    """The client guards against bare short forms locally with ConfigurationError."""
    async with _client(context.credentials) as client:
        term = await client.terms.get("efo", "EFO_1001503")
    return ClientObservation(
        count=1,
        ids=[term.iri] if term.iri else [],
        note="terms.get('efo', 'EFO_1001503'); guards locally with ConfigurationError",
    )


BATTERY = ApiBattery(
    api="ols",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    # OlsSettings defaults to 5 req/s; 2 req/s stays polite.
    min_interval=0.5,
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=SEARCH_URL,
                params={"q": "diabetes", "exact": "notabool", "rows": "1"},
            ),
            baselines={
                "unfiltered": Req(url=SEARCH_URL, params={"q": "diabetes", "rows": "1"})
            },
            notes="Invalid boolean value for the typed exact parameter.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=SEARCH_URL,
                params={"q": "diabetes", "ontologi": "efo", "rows": "1"},
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL, params={"q": "diabetes", "rows": "1"}
                ),
                "filtered": Req(
                    url=SEARCH_URL,
                    params={"q": "diabetes", "ontology": "efo", "rows": "1"},
                ),
            },
            notes="Misspelled ontology filter key (ontologi vs ontology).",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=SEARCH_URL, params={"q": "cell", "rows": "5000"}),
            requested_size=5000,
            documented_max=DOCUMENTED_ROWS_MAX,
            notes="Ten times OLS_DIALECT.max_page_size (500) on a broad query.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=SEARCH_URL,
                params={"q": "cell", "start": "100000", "rows": "10"},
            ),
            baselines={
                "first_page": Req(
                    url=SEARCH_URL,
                    params={"q": "cell", "start": "0", "rows": "10"},
                ),
                "last_in_window_page": Req(
                    url=SEARCH_URL,
                    params={"q": "cell", "start": "9990", "rows": "10"},
                ),
            },
            window=SEARCH_WINDOW,
            notes="Deep Solr start offset (100000) past the 10,000 window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{EFO_TERMS_URL}/{_double_encoded(MISSING_EFO_IRI)}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Syntactically valid double-encoded EFO IRI that does not exist.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=SEARCH_URL,
                params={"q": "diabetes", "ontology": "efo", "rows": "1"},
            ),
            notes="Descriptive: quota headers on an ordinary 200 search.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="ols.double-encoded-iri",
        api="ols",
        description="The Tomcat front end decodes term IRIs once, so a single-"
        "encoded IRI answers HTTP 400 while a double-encoded IRI answers 200.",
        expected_upstream_defect=(
            "Standard single percent-encoding fails with HTTP 400 on the "
            "per-ontology term route."
        ),
        raw=_double_encoded_iri_raw,
        client=_double_encoded_iri_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="ols.short-form-iri-guard",
        api="ols",
        description="Bare short forms like EFO_1001503 are rejected by the "
        "term route; the client guards locally with ConfigurationError.",
        expected_upstream_defect=(
            "Passing a short form instead of a full IRI fails at the server "
            "rather than resolving the term."
        ),
        raw=_short_form_iri_raw,
        client=_short_form_iri_client,
        expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
    ),
]
