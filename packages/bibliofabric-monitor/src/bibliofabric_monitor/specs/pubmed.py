"""The PubMed E-utilities conformance battery and targeted probes."""

import re
from collections.abc import Mapping
from typing import Any

from bibliofabric.pubmed import PubmedClient
from bibliofabric.pubmed.config import PubmedSettings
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
    status_unobserved,
)
from bibliofabric_monitor.transport import RecordedResponse

BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200
ESEARCH = f"{BASE_URL}/esearch.fcgi"
ESUMMARY = f"{BASE_URL}/esummary.fcgi"

#: NCBI documents retmax 10,000 as the per-request maximum; the window probe
#: uses a start far past the 10,000-record retrieval cap.
DOCUMENTED_RETMAX_MAX = 10000

#: The deep-page window: past retstart 9998 esearch answers an in-200 ERROR.
ESEARCH_WINDOW = 10000

_JSON_ERROR_MARK = re.compile(r"<ERROR>(.*?)</ERROR>", re.DOTALL)


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    """Pass optional ``PUBMED_API_KEY`` and ``PUBMED_EMAIL`` query parameters."""
    params: dict[str, str] = {}
    if key := credentials.get("PUBMED_API_KEY"):
        params["api_key"] = key
    if email := credentials.get("PUBMED_EMAIL"):
        params["email"] = email
    return AuthResult(params=params) if params else None


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _esearch_result(response: RecordedResponse) -> dict[str, Any]:
    result = _body(response).get("esearchresult")
    return result if isinstance(result, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    result = _esearch_result(response)
    if "count" in result:
        value = result.get("count")
        return int(value) if isinstance(value, str) and value.isdigit() else None
    summary = _body(response).get("result")
    if isinstance(summary, dict):
        uids = summary.get("uids", [])
        if isinstance(uids, list):
            good = 0
            for uid in uids:
                record = summary.get(str(uid))
                if isinstance(record, dict) and "error" not in record:
                    good += 1
            return good
    return None


def _ids(response: RecordedResponse) -> list[str]:
    idlist = _esearch_result(response).get("idlist", [])
    if isinstance(idlist, list):
        return [str(item) for item in idlist]
    summary = _body(response).get("result")
    if isinstance(summary, dict):
        uids = summary.get("uids", [])
        return [str(item) for item in uids] if isinstance(uids, list) else []
    return []


def _body_readable(response: RecordedResponse) -> bool:
    """True when the body parses as JSON or carries a documented error mark."""
    if _body(response):
        return True
    return _JSON_ERROR_MARK.search(outcome_text(response)) is not None


def _native_error(response: RecordedResponse) -> str | None:
    result = _esearch_result(response)
    error = result.get("ERROR")
    if error is not None:
        return str(error)
    summary = _body(response).get("result")
    if isinstance(summary, dict):
        for uid in summary.get("uids", []):
            record = summary.get(str(uid))
            if isinstance(record, dict) and "error" in record:
                return f"uid {uid}: {record['error']}"
    match = _JSON_ERROR_MARK.search(outcome_text(response))
    return match.group(1).strip() if match else None


def outcome_text(response: RecordedResponse) -> str:
    """Return the body text, tolerating bodies that are not valid JSON."""
    try:
        return response.text()
    except ValueError:
        return ""


def _echoed_page_size(response: RecordedResponse) -> int | None:
    value = _esearch_result(response).get("retmax")
    return int(value) if isinstance(value, str) and value.isdigit() else None


def _has_next_link(response: RecordedResponse) -> bool:  # noqa: ARG001
    return False


def _client(credentials: Mapping[str, str]) -> PubmedClient:
    return PubmedClient(
        PubmedSettings(_env_file=None),
        api_key=credentials.get("PUBMED_API_KEY") or None,
        email=credentials.get("PUBMED_EMAIL") or None,
    )


async def _ids_page(
    context: ProbeContext, note: str, query: str, params: dict[str, str]
) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.ids.search(query=query, page_size=1, params=params)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(r.uid) for r in page.results[:10]],
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    return await _ids_page(
        context,
        "ids.search('malaria', params={'mindate': 'notadate', 'datetype': 'pdat'})",
        "malaria",
        {"mindate": "notadate", "datetype": "pdat"},
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    return await _ids_page(
        context,
        "ids.search('malaria', params={'mindate': '2024/01/01', 'datetpe': 'pdat'})",
        "malaria",
        {"mindate": "2024/01/01", "datetpe": "pdat"},
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.ids.search(query="malaria", page_size=100000)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(r.uid) for r in page.results[:10]],
        note="ids.search('malaria', page_size=100000)",
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.ids.search(
            query="malaria", page_size=20, params={"retstart": "20000"}
        )
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(r.uid) for r in page.results[:10]],
        note="ids.search('malaria', retstart=20000)",
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        summary = await client.summaries.get("99999999999")
    return ClientObservation(
        count=1, ids=[summary.uid or ""], note="summaries.get('99999999999')"
    )


async def _esearch_error_raw(context: ProbeContext) -> Observation:
    """Two caller mistakes that answer 200 with documented error payloads."""
    details: dict[str, Any] = {}
    reproduced = True
    cases = (
        (
            "unknown_db",
            Req(url=ESEARCH, params={"db": "bogus", "term": "x", "retmode": "json"}),
        ),
        ("missing_term", Req(url=ESEARCH, params={"db": "pubmed", "retmode": "json"})),
    )
    for label, request in cases:
        outcome = await context.client.send(
            f"pubmed.esearch-error-200.raw.{label}", request
        )
        if outcome.response is None:
            details["problem"] = outcome.problem or "transport_error"
            return Observation(reproduced=None, details=details)
        status = outcome.response.status_code
        has_error = _native_error(outcome.response) is not None
        details[label] = {"status": status, "error": has_error}
        if status_unobserved(status):
            details["problem"] = f"unobservable_{label}"
            return Observation(reproduced=None, details=details)
        if status in LOUD_REJECTION_STATUSES:
            # A loud rejection of a caller mistake is not a silent 200 error.
            reproduced = False
            continue
        if not _body_readable(outcome.response):
            details["problem"] = f"unreadable_body_{label}"
            return Observation(reproduced=None, details=details)
        reproduced = reproduced and status == HTTP_OK and has_error
    return Observation(reproduced=reproduced, details=details)


async def _esearch_error_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.ids.search(query="x", page_size=1, params={"db": "bogus"})
    return ClientObservation(count=page.total, note="ids.search with db=bogus")


async def _window_cap_raw(context: ProbeContext) -> Observation:
    """Walk retstart towards the 10,000-record cap and record each answer."""
    details: dict[str, Any] = {}
    reproduced = False
    for start in ("9990", "9998", "10000"):
        outcome = await context.client.send(
            f"pubmed.window-cap.raw.retstart{start}",
            Req(
                url=ESEARCH,
                params={
                    "db": "pubmed",
                    "term": "malaria",
                    "retmode": "json",
                    "retmax": "100",
                    "retstart": start,
                },
            ),
        )
        if outcome.response is None:
            details["problem"] = outcome.problem or "transport_error"
            return Observation(reproduced=None, details=details)
        status = outcome.response.status_code
        error = _native_error(outcome.response)
        details[start] = {"status": status, "error": (error or "")[:120] or None}
        if start == "10000":
            if status_unobserved(status):
                details["problem"] = f"unobservable_retstart{start}"
                return Observation(reproduced=None, details=details)
            if status == HTTP_OK and not _body_readable(outcome.response):
                details["problem"] = "unreadable_body"
                return Observation(reproduced=None, details=details)
            if status in LOUD_REJECTION_STATUSES:
                # A loud rejection at the cap boundary is not a silent 200 error.
                reproduced = False
            else:
                reproduced = status == HTTP_OK and error is not None
    return Observation(reproduced=reproduced, details=details)


async def _post_json_raw(context: ProbeContext) -> Observation:
    """POST a JSON body; E-utilities read POST bodies only as form data."""
    details: dict[str, Any] = {}
    json_outcome = await context.client.send(
        "pubmed.post-json-ignored.raw.json_body",
        Req(
            url=ESEARCH,
            method="POST",
            headers={"Content-Type": "application/json"},
            json={"db": "pubmed", "term": "malaria", "retmode": "json"},
        ),
    )
    if json_outcome.response is None:
        details["problem"] = json_outcome.problem or "transport_error"
        return Observation(reproduced=None, details=details)
    form_outcome = await context.client.send(
        "pubmed.post-json-ignored.raw.form_body",
        Req(
            url=ESEARCH,
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={"db": "pubmed", "term": "malaria", "retmode": "json"},
        ),
    )
    if form_outcome.response is None:
        details["problem"] = form_outcome.problem or "transport_error"
        return Observation(reproduced=None, details=details)
    json_is_xml_error = "Empty term" in outcome_text(json_outcome.response) or (
        "<ERROR>" in outcome_text(json_outcome.response)
    )
    form_ok = form_outcome.response.status_code == HTTP_OK and bool(
        _esearch_result(form_outcome.response)
    )
    json_status = json_outcome.response.status_code
    form_status = form_outcome.response.status_code
    details["json_body"] = {
        "status": json_status,
        "xml_error": json_is_xml_error,
    }
    details["form_body"] = {
        "status": form_status,
        "parsed": form_ok,
    }
    if form_status != HTTP_OK or not form_ok:
        # The form control answer is missing, so the comparison is unusable.
        details["problem"] = "unobservable_form_control"
        return Observation(reproduced=None, details=details)
    if status_unobserved(json_status):
        return Observation(reproduced=None, details=details)
    if json_status in LOUD_REJECTION_STATUSES:
        # A loud rejection of the JSON body is not a silent empty term.
        return Observation(reproduced=False, details=details)
    if json_status != HTTP_OK:
        return Observation(reproduced=None, details=details)
    if not _body_readable(json_outcome.response) and not json_is_xml_error:
        details["problem"] = "unreadable_json_body"
        return Observation(reproduced=None, details=details)
    return Observation(
        reproduced=json_is_xml_error and form_ok,
        details=details,
    )


async def _unknown_uid_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "pubmed.esummary-unknown-uid.raw",
        Req(
            url=ESUMMARY,
            params={"db": "pubmed", "id": "99999999999", "retmode": "json"},
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    error = _native_error(outcome.response)
    details = {"status": status, "error": error}
    if status_unobserved(status):
        return Observation(reproduced=None, details=details)
    if status in LOUD_REJECTION_STATUSES:
        # A loud rejection of the unknown uid is not a silent 200 error.
        return Observation(reproduced=False, details=details)
    if status != HTTP_OK:
        return Observation(reproduced=None, details=details)
    if not _body_readable(outcome.response):
        return Observation(
            reproduced=None, details={**details, "problem": "unreadable_body"}
        )
    return Observation(reproduced=error is not None, details=details)


async def _unknown_uid_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        summary = await client.summaries.get("99999999999")
    return ClientObservation(
        count=1, ids=[summary.uid or ""], note="summaries.get('99999999999')"
    )


BATTERY = ApiBattery(
    api="pubmed",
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
                url=ESEARCH,
                params={
                    "db": "pubmed",
                    "term": "malaria",
                    "mindate": "notadate",
                    "datetype": "pdat",
                    "retmode": "json",
                    "retmax": "1",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=ESEARCH,
                    params={
                        "db": "pubmed",
                        "term": "malaria",
                        "retmode": "json",
                        "retmax": "1",
                    },
                )
            },
            client_call=_p1_client,
            notes="Invalid value for a typed date filter (mindate needs YYYY/MM/DD); "
            "live answers 200 with the unfiltered count.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=ESEARCH,
                params={
                    "db": "pubmed",
                    "term": "malaria",
                    "mindate": "2024/01/01",
                    "datetpe": "pdat",
                    "retmode": "json",
                    "retmax": "1",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=ESEARCH,
                    params={
                        "db": "pubmed",
                        "term": "malaria",
                        "retmode": "json",
                        "retmax": "1",
                    },
                ),
                "filtered": Req(
                    url=ESEARCH,
                    params={
                        "db": "pubmed",
                        "term": "malaria",
                        "mindate": "2024/01/01",
                        "datetype": "pdat",
                        "retmode": "json",
                        "retmax": "1",
                    },
                ),
            },
            client_call=_p2_client,
            notes="Typo of the real datetype parameter key.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=ESEARCH,
                params={
                    "db": "pubmed",
                    "term": "malaria",
                    "retmode": "json",
                    "retmax": "100000",
                },
            ),
            requested_size=100000,
            documented_max=DOCUMENTED_RETMAX_MAX,
            client_call=_p3_client,
            notes="Ten times the documented retmax maximum.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=ESEARCH,
                params={
                    "db": "pubmed",
                    "term": "malaria",
                    "retmode": "json",
                    "retmax": "20",
                    "retstart": "20000",
                },
            ),
            baselines={
                "first_page": Req(
                    url=ESEARCH,
                    params={
                        "db": "pubmed",
                        "term": "malaria",
                        "retmode": "json",
                        "retmax": "20",
                        "retstart": "0",
                    },
                ),
                "last_in_window_page": Req(
                    url=ESEARCH,
                    params={
                        "db": "pubmed",
                        "term": "malaria",
                        "retmode": "json",
                        "retmax": "20",
                        "retstart": "9978",
                    },
                ),
            },
            requested_size=20,
            documented_max=20,
            window=ESEARCH_WINDOW,
            client_call=_p4_client,
            notes="retstart 20000, past the documented 10,000-record retrieval cap; "
            "the live answer is a 200 esearchresult.ERROR body.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=ESUMMARY,
                params={"db": "pubmed", "id": "99999999999", "retmode": "json"},
            ),
            client_call=_p5_client,
            notes="Syntactically valid unassigned PMID on esummary; the documented "
            "answer is a 200 record whose error field says cannot get document summary.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=ESEARCH,
                params={
                    "db": "pubmed",
                    "term": "malaria",
                    "retmode": "json",
                    "retmax": "1",
                },
            ),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="pubmed.esearch-error-200",
        api="pubmed",
        item_ids=["pubmed-01"],
        description=(
            "Caller mistakes answer HTTP 200: an unknown db returns esearchresult.ERROR "
            "as JSON, and a missing term returns an XML document with an ERROR element."
        ),
        expected_upstream_defect=(
            "Both requests answer 200 with documented error payloads instead of an "
            "error status, so a status-only client records an empty result."
        ),
        raw=_esearch_error_raw,
        client=_esearch_error_client,
        expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
    ),
    TargetedProbe(
        probe_id="pubmed.esearch-window-cap",
        api="pubmed",
        item_ids=["pubmed-02"],
        description=(
            "esearch can retrieve only the first 10,000 records of a query; past "
            "retstart 9998 it answers an esearchresult.ERROR in a 200 body."
        ),
        expected_upstream_defect=(
            "retstart 10000 answers HTTP 200 with an esearchresult.ERROR text instead "
            "of an error status or a clean empty page."
        ),
        raw=_window_cap_raw,
        client=None,
        repeats=1,
    ),
    TargetedProbe(
        probe_id="pubmed.post-json-ignored",
        api="pubmed",
        item_ids=["pubmed-03"],
        description=(
            "A JSON body sent by POST is ignored; the answer is the XML Empty term "
            "error document, because E-utilities read POST bodies only as "
            "form-urlencoded."
        ),
        expected_upstream_defect=(
            "The same POST with an application/json body answers the XML Empty term "
            "error while the form-encoded POST answers results."
        ),
        raw=_post_json_raw,
        client=None,
        repeats=1,
    ),
    TargetedProbe(
        probe_id="pubmed.esummary-unknown-uid",
        api="pubmed",
        item_ids=["pubmed-04"],
        description=(
            "A uid the database does not know answers HTTP 200 with a per-uid record "
            "whose error field says cannot get document summary."
        ),
        expected_upstream_defect=(
            "esummary answers 200 with a stub record carrying uid and error instead "
            "of an error status."
        ),
        raw=_unknown_uid_raw,
        client=_unknown_uid_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
]
