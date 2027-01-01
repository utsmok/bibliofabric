"""Regression tests for the five T0 misclassification fixes; no network.

The fixtures are trimmed copies of the stored T0 responses under
data/probes/T0. The pubmed and openlibrary responses were recorded with
``license_allows_excerpt=False`` and their bodies are not stored, so those
fixtures follow the recorded shape: the pubmed body from the APIError
message in the T0 result row, the openlibrary bodies from the
``/search.json`` document shape with 12 docs (the stored P2 and P6
responses have the same sha256, so one fixture serves both).
"""

import asyncio
import json
from typing import Any, cast

import httpx

from bibliofabric_monitor.classify import (
    RawOutcome,
    RawRecord,
    SilentKind,
    _warnings_mention_clamp,
    classify_raw,
    client_returned,
)
from bibliofabric_monitor.runner import (
    Baseline,
    TransportOutcome,
    _CaseExecution,
    _record_from,
    _repair_missing_baselines,
    _run_targeted,
    _with_auth,
)
from bibliofabric_monitor.spec import (
    ClientOutcome,
    ErrorConvention,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
)
from bibliofabric_monitor.specs.arxiv import _max_results_zero_raw
from bibliofabric_monitor.specs.lobidgnd import _deep_offset_raw
from bibliofabric_monitor.specs.openlibrary import BATTERY as OPENLIBRARY_BATTERY
from bibliofabric_monitor.specs.pubmed import _native_error
from bibliofabric_monitor.specs.ukrigtr import _comma_facet_client, _comma_facet_raw
from bibliofabric_monitor.transport import RecordedResponse, RecordingClient

_PUBMED_P4_BODY = (
    b'{"header": {"type": "esearch", "version": "0.3"}, '
    b'"esearchresult": {"count": "366789", "retmax": "20", '
    b'"idlist": ["35600857", "35593136"], '
    b'"ERROR": "Physical end of stream exceeded\x10"}}'
)

_DBLP_ANUBIS_HTML = (
    b"<!DOCTYPE html>\n<html><head><title>Anubis</title></head>"
    b"<body><h1>Making sure you're not a bot</h1>"
    b"<p>Anubis blocked this request because it looks automated.</p>"
    b"</body></html>"
)

# The ISSN Portal serves the LTWA as an HTML table; an oversize page size
# answers 200 with a page that has no rows and names no challenge.
_ISSN_LTWA_HTML = (
    b"<!DOCTYPE html>\n<html><head><title>LTWA</title></head><body>"
    b"<table><thead><tr><th>Abbreviation</th><th>Word</th></tr></thead>"
    b"<tbody></tbody></table><p>No results</p></body></html>"
)

# The head of the real DBLP answer at T0. The word Anubis first appears at
# character 1168, outside the 500 characters the record keeps.
_DBLP_ANUBIS_HEAD = (
    '<!doctype html><html lang="en"><head>'
    "<title>Making sure you&#39;re not a bot!</title>"
    '<link rel="stylesheet" href="/.within.website/x/xess/xess.min.css">'
    '<meta name="viewport" content="width=device-width, initial-scale=1.0">'
    '<meta name="robots" content="noindex,nofollow"><style>'
)

_WIKIDATA_WARNINGS = {
    "wbsearchentities": {
        "*": 'The value "500" for parameter "limit" must be between 0 and 50.'
    }
}

# The T0 P2 and P6 responses share one sha256; 12 docs is the stored shape.
_OPENLIBRARY_SEARCH_BODY = json.dumps(
    {
        "numFound": 12,
        "docs": [{"key": f"/works/OL{i}W"} for i in range(1, 13)],
    }
).encode()


def _response(
    body: bytes, status: int = 200, content_type: str = "application/json"
) -> RecordedResponse:
    return RecordedResponse(
        status_code=status,
        headers={"content-type": content_type},
        body=body,
        elapsed_ms=5,
        sha256="0" * 64,
        method="GET",
        url="https://example.test/",
        excerpt=None,
    )


def record(probe: Probe, **kwargs: Any) -> RawRecord:
    return RawRecord(
        probe=probe,
        error_convention=kwargs.pop("error_convention", ErrorConvention.HTTP_STATUS),
        **kwargs,
    )


def test_control_character_body_is_body_signalled() -> None:
    """pubmed.battery.P4: a 200 body with a raw control character and ERROR."""
    response = _response(_PUBMED_P4_BODY)
    try:
        json.loads(response.body)
        strict_parse_failed = False
    except json.JSONDecodeError:
        strict_parse_failed = True
    assert strict_parse_failed
    body_error = _native_error(response)
    assert body_error is not None
    result = classify_raw(
        record(
            Probe.P4,
            error_convention=ErrorConvention.AD_HOC_BODY,
            status_code=200,
            body_error=body_error,
            content_type=response.headers["content-type"],
        )
    )
    assert result.outcome is RawOutcome.BODY_SIGNALLED


def test_window_cap_error_element_reproduces() -> None:
    """pubmed.esearch-window-cap: the lenient parse exposes esearchresult.ERROR."""
    assert _native_error(_response(_PUBMED_P4_BODY)) is not None


def test_anubis_html_is_inconclusive_challenge_page() -> None:
    """dblp.battery.P3/P4: an HTML interstitial is not an API answer."""
    html_head = _DBLP_ANUBIS_HTML.decode()[:500]
    for probe, kwargs in (
        (Probe.P3, {"requested_size": 100}),
        (Probe.P4, {"offset": 20000}),
    ):
        result = classify_raw(
            record(
                probe,
                status_code=202,
                content_type="text/html; charset=utf-8",
                body_head=html_head,
                **kwargs,
            )
        )
        assert result.outcome is RawOutcome.INCONCLUSIVE
        assert result.reason == "challenge_page"
    challenge = classify_raw(
        record(
            Probe.P3,
            status_code=200,
            content_type="application/json",
            body_head=html_head,
            requested_size=100,
        )
    )
    assert challenge.reason == "challenge_page"


def test_challenge_page_client_outcome_is_not_a_detection() -> None:
    response = _response(_DBLP_ANUBIS_HTML, status=202, content_type="text/html")
    classification = classify_raw(
        record(
            Probe.P3,
            status_code=202,
            content_type=response.headers["content-type"],
            body_head=response.text()[:500],
            requested_size=100,
        )
    )
    assert (
        client_returned(record(Probe.P3, requested_size=100), classification, None)
        is ClientOutcome.CLIENT_RETURNED_CORRECT
    )


def test_html_table_answer_is_not_a_challenge_page() -> None:
    """issn.battery.P3: the LTWA HTML table is an API answer, not an interstitial."""
    result = classify_raw(
        record(
            Probe.P3,
            status_code=200,
            content_type="text/html; charset=utf-8",
            body_head=_ISSN_LTWA_HTML.decode(),
            requested_size=1000,
            returned_count=0,
        )
    )
    assert result.outcome is RawOutcome.SILENT
    assert result.silent_kind is SilentKind.CLAMP


def test_real_anubis_head_is_a_challenge_page() -> None:
    """dblp.battery.P3/P4: the kept head of the real page decides."""
    for probe, kwargs in (
        (Probe.P3, {"requested_size": 100}),
        (Probe.P4, {"offset": 60000}),
    ):
        result = classify_raw(
            record(
                probe,
                status_code=202,
                content_type="text/html; charset=utf-8",
                body_head=_DBLP_ANUBIS_HEAD,
                **kwargs,
            )
        )
        assert result.outcome is RawOutcome.INCONCLUSIVE
        assert result.reason == "challenge_page"


def test_p4_without_ids_or_total_is_inconclusive() -> None:
    """A 2xx page that yields neither ids nor a total cannot be honoured."""
    result = classify_raw(record(Probe.P4, status_code=200, offset=20000))
    assert result.outcome is RawOutcome.INCONCLUSIVE
    assert result.reason == "p4_no_ids_no_total"


def test_p4_empty_page_whose_count_is_its_length_is_inconclusive() -> None:
    """A page past no documented window with no total stays inconclusive."""
    result = classify_raw(
        record(
            Probe.P4,
            status_code=200,
            count=0,
            first_page_ids=["Q1", "Q2"],
            last_in_window_ids=["Q9981", "Q9982"],
        )
    )
    assert result.outcome is RawOutcome.INCONCLUSIVE
    assert result.reason == "p4_no_ids_no_total"


def test_p4_empty_page_at_documented_window_is_honored() -> None:
    """wikidata.battery.P4: the empty page at the documented cap is expected.

    MediaWiki stops continuation at its window (10000); past it the route
    answers an empty search list with no error, so the answer is the
    documented behavior, not an inconclusive reading.
    """
    result = classify_raw(
        record(
            Probe.P4,
            status_code=200,
            count=0,
            window=10000,
            offset=10000,
            first_page_ids=["Q1", "Q2"],
            last_in_window_ids=["Q9981", "Q9982"],
        )
    )
    assert result.outcome is RawOutcome.HONORED
    assert result.reason == "p4_empty_page_past_documented_window"
    assert result.details["window"] == 10000


def test_p4_empty_page_with_total_and_unknown_offset_is_inconclusive() -> None:
    """Without the offset nothing says whether the reported total reaches past it."""
    result = classify_raw(record(Probe.P4, status_code=200, count=311))
    assert result.outcome is RawOutcome.INCONCLUSIVE
    assert result.reason == "p4_no_ids_no_offset"


def test_p4_empty_page_with_total_below_the_offset_is_honoured() -> None:
    """A reported total below the offset proves that the page lay past the end."""
    result = classify_raw(record(Probe.P4, status_code=200, count=311, offset=10000))
    assert result.outcome is RawOutcome.HONORED


def test_p4_new_records_beyond_the_window_are_honoured() -> None:
    """The positive path: records that neither baseline holds are new."""
    result = classify_raw(
        record(
            Probe.P4,
            status_code=200,
            ids=["n1", "n2"],
            first_page_ids=["a", "b"],
            last_in_window_ids=["x", "y"],
            offset=10000,
        )
    )
    assert result.outcome is RawOutcome.HONORED


def test_p4_failed_baseline_is_inconclusive_with_that_reason() -> None:
    """A failed baseline leaves the deep page undecided when nothing else shows a failure."""
    present = {
        "first_page": "last_in_window_ids",
        "last_in_window_page": "first_page_ids",
    }
    for name, other in present.items():
        result = classify_raw(
            record(
                Probe.P4,
                status_code=200,
                ids=["a", "b", "c"],
                offset=10000,
                baseline_problems={
                    name: f"baseline_{name}_transport_error_ConnectError"
                },
                **{other: ["x", "y", "z"]},
            )
        )
        assert result.outcome is RawOutcome.INCONCLUSIVE
        assert result.reason == f"baseline_{name}_transport_error_ConnectError"
        assert result.details == {"missing_baselines": [name]}


def test_p4_proven_wrap_survives_a_failed_other_baseline() -> None:
    """A first page equal to the deep page proves the wrap without the other baseline."""
    result = classify_raw(
        record(
            Probe.P4,
            status_code=200,
            ids=["a", "b", "c"],
            first_page_ids=["a", "b", "c"],
            offset=10000,
            baseline_problems={
                "last_in_window_page": (
                    "baseline_last_in_window_page_transport_error_ConnectError"
                )
            },
        )
    )
    assert result.outcome is RawOutcome.SILENT
    assert result.silent_kind is SilentKind.WRAP


def test_p4_baseline_without_ids_is_inconclusive() -> None:
    """A baseline that succeeded but yielded no ids voids the overlap verdict."""
    result = classify_raw(
        record(
            Probe.P4,
            status_code=200,
            ids=["n1", "n2", "n3"],
            first_page_ids=[],
            last_in_window_ids=["x", "y", "z"],
            offset=10000,
        )
    )
    assert result.outcome is RawOutcome.INCONCLUSIVE
    assert result.reason == "p4_baseline_without_ids"


def test_wikidata_warning_is_signalled_clamp() -> None:
    """wikidata.battery.P3: the body's warnings element reports the clamp."""
    result = classify_raw(
        record(
            Probe.P3,
            error_convention=ErrorConvention.AD_HOC_BODY,
            status_code=200,
            count=50,
            returned_count=50,
            requested_size=500,
            documented_max=50,
            warnings_text=json.dumps(_WIKIDATA_WARNINGS),
        )
    )
    assert result.outcome is RawOutcome.SIGNALLED_CLAMP


def test_rate_limit_warning_is_not_a_clamp_disclosure() -> None:
    """A rate-limit warning carries "limit" and the requested number, not a clamp."""
    result = classify_raw(
        record(
            Probe.P3,
            status_code=200,
            count=50,
            returned_count=50,
            requested_size=500,
            documented_max=50,
            warnings_text="rate limit: 500 requests per hour",
        )
    )
    assert result.outcome is RawOutcome.SILENT
    assert result.silent_kind is SilentKind.CLAMP


def test_quota_warning_is_not_a_clamp_disclosure() -> None:
    """Throughput texts name "limit" and a requested number but no page size."""
    for text in (
        "Too Many Requests: limit 1000 per day",
        "You have used 500 of your 500 limit",
    ):
        rec = record(
            Probe.P3,
            status_code=200,
            count=500,
            returned_count=500,
            requested_size=1000,
            documented_max=500,
            warnings_text=text,
        )
        assert not _warnings_mention_clamp(rec), text
        assert classify_raw(rec).outcome is RawOutcome.SILENT


def test_clamp_wording_without_size_words_is_a_disclosure() -> None:
    """A disclosure may say "treated as" or "truncated" instead of size or max."""
    for text in (
        "per_page must be between 1 and 200. Your request for 500 was treated as 200",
        "results truncated to 200",
    ):
        result = classify_raw(
            record(
                Probe.P3,
                status_code=200,
                count=200,
                returned_count=200,
                requested_size=500,
                documented_max=200,
                warnings_text=text,
            )
        )
        assert result.outcome is RawOutcome.SIGNALLED_CLAMP, text


def test_missing_requested_size_is_not_a_clamp_disclosure() -> None:
    """Without a requested size the text must still contain the maximum."""
    rec = record(
        Probe.P3,
        status_code=200,
        count=50,
        returned_count=50,
        requested_size=None,
        documented_max=50,
        warnings_text="parameter limit is 1500",
    )
    assert not _warnings_mention_clamp(rec)


def test_p1_422_without_baseline_is_conformant_status() -> None:
    """openlibrary.battery.P1: a 4xx answer decides even without a baseline."""
    result = classify_raw(
        record(
            Probe.P1,
            status_code=422,
            baseline_problems={
                "unfiltered": "baseline_unfiltered_transport_error_ConnectError"
            },
        )
    )
    assert result.outcome is RawOutcome.CONFORMANT_STATUS


def test_ignored_filter_uses_another_probe_response_as_baseline() -> None:
    """openlibrary.battery.P2: the P6 response serves as the unfiltered baseline."""
    probe_response = _response(_OPENLIBRARY_SEARCH_BODY)
    p2_case = next(case for case in OPENLIBRARY_BATTERY.cases if case.probe is Probe.P2)
    p6_case = next(case for case in OPENLIBRARY_BATTERY.cases if case.probe is Probe.P6)
    outcome = TransportOutcome(response=probe_response)
    p2_baselines = {"unfiltered": Baseline()}
    p2_record = _record_from(
        OPENLIBRARY_BATTERY,
        p2_case,
        outcome,
        p2_baselines,
        {"unfiltered": "baseline_unfiltered_transport_error_ConnectError"},
    )
    p2_execution = _execution(
        OPENLIBRARY_BATTERY,
        p2_case,
        p2_record,
        outcome,
        p2_baselines,
        {"unfiltered": _with_auth(None, p2_case.baselines["unfiltered"])},
        _with_auth(None, p2_case.request),
        {"unfiltered": "baseline_unfiltered_transport_error_ConnectError"},
    )
    p6_execution = _execution(
        OPENLIBRARY_BATTERY,
        p6_case,
        _record_from(OPENLIBRARY_BATTERY, p6_case, outcome, {}, {}),
        outcome,
        {},
        {},
        _with_auth(None, p6_case.request),
        {},
    )
    _repair_missing_baselines(OPENLIBRARY_BATTERY, [p2_execution, p6_execution])
    assert p2_execution.failed_baselines == {}
    assert p2_execution.record.unfiltered_count == 12
    result = classify_raw(p2_execution.record)
    assert result.outcome is RawOutcome.SILENT
    assert result.silent_kind is SilentKind.IGNORED_FILTER


def test_repair_keeps_unrepaired_failed_baseline_on_record() -> None:
    """openlibrary.battery.P2: a failed filtered baseline with no donor stays."""
    probe_response = _response(_OPENLIBRARY_SEARCH_BODY)
    p2_case = next(case for case in OPENLIBRARY_BATTERY.cases if case.probe is Probe.P2)
    p6_case = next(case for case in OPENLIBRARY_BATTERY.cases if case.probe is Probe.P6)
    outcome = TransportOutcome(response=probe_response)
    p2_baselines = {"unfiltered": Baseline(), "filtered": Baseline()}
    failed = {
        "unfiltered": "baseline_unfiltered_transport_error_ConnectError",
        "filtered": "baseline_filtered_status_429_after_retry",
    }
    p2_record = _record_from(
        OPENLIBRARY_BATTERY, p2_case, outcome, p2_baselines, failed
    )
    p2_execution = _execution(
        OPENLIBRARY_BATTERY,
        p2_case,
        p2_record,
        outcome,
        p2_baselines,
        {
            "unfiltered": _with_auth(None, p2_case.baselines["unfiltered"]),
            "filtered": _with_auth(None, p2_case.baselines["filtered"]),
        },
        _with_auth(None, p2_case.request),
        dict(failed),
    )
    p6_execution = _execution(
        OPENLIBRARY_BATTERY,
        p6_case,
        _record_from(OPENLIBRARY_BATTERY, p6_case, outcome, {}, {}),
        outcome,
        {},
        {},
        _with_auth(None, p6_case.request),
        {},
    )
    _repair_missing_baselines(OPENLIBRARY_BATTERY, [p2_execution, p6_execution])
    assert p2_execution.failed_baselines == {
        "filtered": "baseline_filtered_status_429_after_retry"
    }
    assert p2_execution.record.baseline_problems == {
        "filtered": "baseline_filtered_status_429_after_retry"
    }
    assert p2_execution.record.unfiltered_count == 12


def _execution(
    battery: Any,
    case: Any,
    record_value: Any,
    outcome: Any,
    baselines: dict[str, Any],
    merged_baselines: dict[str, Any],
    merged_request: Any,
    failed_baselines: dict[str, str],
) -> Any:
    return _CaseExecution(
        battery=battery,
        case=case,
        record=record_value,
        outcome=outcome,
        baselines=baselines,
        merged_baselines=merged_baselines,
        merged_request=merged_request,
        failed_baselines=failed_baselines,
    )


def _client_with_transport(
    handler: Any, tmp_path: Any
) -> tuple[RecordingClient, httpx.AsyncClient]:
    http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    client = RecordingClient(
        api="test",
        min_interval=0.0,
        raw_dir=tmp_path,
        sink=lambda row: None,
        user_agent="bibliofabric-monitor/test (mailto test@example.org)",
        http_client=http_client,
    )
    return client, http_client


def test_transport_error_is_retried_once_with_backoff(tmp_path: Any) -> None:
    """A ConnectError gets one bounded retry; the second attempt succeeds."""
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise httpx.ConnectError("connection refused", request=request)
        return httpx.Response(200, json={"ok": True})

    async def run() -> Any:
        client, http_client = _client_with_transport(handler, tmp_path)
        try:
            return await client.send("test.ref", Req(url="https://example.test/"))
        finally:
            await http_client.aclose()

    outcome = asyncio.run(run())
    assert attempts == 2
    assert outcome.problem is None
    assert outcome.response is not None
    assert outcome.response.status_code == 200


def test_transport_error_still_failing_stays_a_problem(tmp_path: Any) -> None:
    """After the bounded retry a failing transport stays a named problem."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    async def run() -> Any:
        client, http_client = _client_with_transport(handler, tmp_path)
        try:
            return await client.send("test.ref", Req(url="https://example.test/"))
        finally:
            await http_client.aclose()

    outcome = asyncio.run(run())
    assert outcome.problem == "transport_error_ConnectError"


class _StubClient:
    """Probe-context client stand-in that answers each ref with one response."""

    def __init__(self, responses: dict[str, RecordedResponse]) -> None:
        self._responses = responses

    async def send(self, ref: str, req: Req) -> TransportOutcome:
        return TransportOutcome(response=self._responses[ref])


def _member_body(ids: list[str], total: int) -> bytes:
    return json.dumps(
        {"totalItems": total, "member": [{"id": id_value} for id_value in ids]}
    ).encode()


def _lobidgnd_context(first: RecordedResponse, deep: RecordedResponse) -> ProbeContext:
    return ProbeContext(
        client=cast(
            RecordingClient,
            _StubClient(
                {
                    "lobidgnd.deep-offset-wrap.first": first,
                    "lobidgnd.deep-offset-wrap.deep": deep,
                }
            ),
        ),
        credentials={},
        api="lobidgnd",
    )


def test_deep_offset_past_end_is_inconclusive_not_reproduced() -> None:
    """lobidgnd.deep-offset-wrap: from=10000 past a 311-record query answers empty."""
    first = _response(_member_body(["A1", "A2", "A3"], 311))
    deep = _response(_member_body([], 311))
    observation = asyncio.run(_deep_offset_raw(_lobidgnd_context(first, deep)))
    assert observation.reproduced is None
    assert observation.details["problem"] == "deep_offset_past_end"
    assert observation.details["first_total"] == 311
    assert observation.details["first_ids"] == ["A1", "A2", "A3"]
    assert observation.details["deep_ids"] == []


def test_deep_offset_repeating_ids_is_reproduced() -> None:
    """lobidgnd.deep-offset-wrap: a deep page past the window that repeats first ids."""
    first = _response(_member_body(["A1", "A2", "A3"], 20000))
    deep = _response(_member_body(["A1", "A2", "A3"], 20000))
    observation = asyncio.run(_deep_offset_raw(_lobidgnd_context(first, deep)))
    assert observation.reproduced is True
    assert "problem" not in observation.details


def test_deep_offset_person_non_wrapping_is_not_reproduced() -> None:
    """lobidgnd.deep-offset-wrap: queries type:Person and classifies distinct pages."""
    sent: dict[str, Req] = {}

    class _RecordingStub(_StubClient):
        async def send(self, ref: str, req: Req) -> TransportOutcome:
            sent[ref] = req
            return await super().send(ref, req)

    first = _response(_member_body(["P1", "P2", "P3"], 6_715_586))
    deep = _response(_member_body(["P10001", "P10002", "P10003"], 6_715_586))
    context = ProbeContext(
        client=cast(
            RecordingClient,
            _RecordingStub(
                {
                    "lobidgnd.deep-offset-wrap.first": first,
                    "lobidgnd.deep-offset-wrap.deep": deep,
                }
            ),
        ),
        credentials={},
        api="lobidgnd",
    )
    observation = asyncio.run(_deep_offset_raw(context))
    assert observation.reproduced is False
    assert "problem" not in observation.details
    assert sent["lobidgnd.deep-offset-wrap.first"].params["q"] == "type:Person"
    assert sent["lobidgnd.deep-offset-wrap.deep"].params["q"] == "type:Person"
    assert sent["lobidgnd.deep-offset-wrap.deep"].params["from"] == "10000"


def _arxiv_context(response: RecordedResponse) -> ProbeContext:
    return ProbeContext(
        client=cast(
            RecordingClient,
            _StubClient({"arxiv.max-results-zero.raw": response}),
        ),
        credentials={},
        api="arxiv",
    )


def _arxiv_error_feed(scheme: str = "https") -> bytes:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<feed xmlns="http://www.w3.org/2005/Atom">'
        "<entry>"
        f"<id>{scheme}://arxiv.org/api/errors#invalid_max_results</id>"
        "<summary>max_results must be greater than 0</summary>"
        "</entry>"
        "</feed>"
    ).encode()


def _arxiv_result_feed(entry_count: int) -> bytes:
    entries = "".join(
        f"<entry><id>http://arxiv.org/abs/2401.0000{i}</id></entry>"
        for i in range(entry_count)
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<feed xmlns="http://www.w3.org/2005/Atom" '
        'xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">'
        "<opensearch:totalResults>42</opensearch:totalResults>"
        f"{entries}"
        "</feed>"
    ).encode()


def test_arxiv_max_results_zero_500_atom_error_feed_is_reproduced() -> None:
    """arxiv.max-results-zero: HTTP 500 with an Atom error feed reproduces."""
    for scheme in ("https", "http"):
        response = _response(_arxiv_error_feed(scheme), status=500)
        observation = asyncio.run(_max_results_zero_raw(_arxiv_context(response)))
        assert observation.reproduced is True
        assert observation.details["status"] == 500
        assert observation.details["atom_error_feed"] is True


def test_arxiv_max_results_zero_500_non_atom_is_inconclusive() -> None:
    """arxiv.max-results-zero: a non-Atom HTTP 500 gateway error stays inconclusive."""
    response = _response(
        b"<html><body>500 Internal Server Error</body></html>", status=500
    )
    observation = asyncio.run(_max_results_zero_raw(_arxiv_context(response)))
    assert observation.reproduced is None
    assert observation.details["status"] == 500
    assert observation.details["atom_error_feed"] is False


def test_arxiv_max_results_zero_200_zero_or_one_entry() -> None:
    """arxiv.max-results-zero: HTTP 200 classifies 0 entries as fixed, 1 as reproduced."""
    zero = asyncio.run(
        _max_results_zero_raw(
            _arxiv_context(_response(_arxiv_result_feed(0), status=200))
        )
    )
    assert zero.reproduced is False
    assert zero.details["count"] == 0
    assert zero.details["total_results"] == 42

    one = asyncio.run(
        _max_results_zero_raw(
            _arxiv_context(_response(_arxiv_result_feed(1), status=200))
        )
    )
    assert one.reproduced is True
    assert one.details["count"] == 1
    assert one.details["total_results"] == 42


def test_json_repaired_flag_marks_only_lenient_parses() -> None:
    """A raw control character forces the second parse; a clean body does not."""
    broken = _response(b'{"message": "bad\x10value"}')
    assert broken.json_repaired is False
    assert broken.json() == {"message": "badvalue"}
    assert broken.json_repaired is True
    clean = _response(b'{"ok": true}')
    assert clean.json() == {"ok": True}
    assert clean.json_repaired is False


def test_record_body_head_is_the_first_500_characters() -> None:
    """_record_from keeps 500 characters of the decoded head, not the whole body."""
    body = ("é" * 600).encode()
    response = _response(body)
    p6_case = next(case for case in OPENLIBRARY_BATTERY.cases if case.probe is Probe.P6)
    record_value = _record_from(
        OPENLIBRARY_BATTERY,
        p6_case,
        TransportOutcome(response=response),
        {},
        {},
    )
    assert record_value.body_head == "é" * 500
    assert record_value.body_head == response.head()[:500]


def test_comma_facet_compares_against_the_repeated_form() -> None:
    """ukrigtr.comma-facet: none or 11 of 66,665 awards is the silent wrong result."""

    sent: dict[str, Req] = {}

    class _RecordingStub(_StubClient):
        async def send(self, ref: str, req: Req) -> TransportOutcome:
            sent[ref] = req
            return await super().send(ref, req)

    def context(comma_total: int, repeated_total: int) -> ProbeContext:
        def body(total: int) -> RecordedResponse:
            envelope = {"paging": {"page": 1, "size": 100, "totalSize": total}}
            return _response(json.dumps(envelope).encode())

        return ProbeContext(
            client=cast(
                RecordingClient,
                _RecordingStub(
                    {
                        "ukrigtr.comma-facet.raw.comma": body(comma_total),
                        "ukrigtr.comma-facet.raw.repeated": body(repeated_total),
                    }
                ),
            ),
            credentials={},
            api="ukrigtr",
        )

    observed = asyncio.run(_comma_facet_raw(context(11, 66_665)))
    assert observed.reproduced is True
    assert observed.details["total_comma"] == 11
    assert observed.details["total_repeated"] == 66_665
    repeated_url = sent["ukrigtr.comma-facet.raw.repeated"].url
    assert repeated_url.endswith("?funder=BBSRC&funder=EPSRC&size=100&page=1")
    assert asyncio.run(_comma_facet_raw(context(0, 66_665))).reproduced is True
    assert asyncio.run(_comma_facet_raw(context(66_665, 66_665))).reproduced is False
    undecided = asyncio.run(_comma_facet_raw(context(0, 0)))
    assert undecided.reproduced is None
    assert undecided.details["problem"] == "repeated_form_matches_nothing"


def test_ukrigtr_410_control_response_marks_the_probe_retired() -> None:
    """ukrigtr.comma-facet: a 410 control response retires the probe.

    The retired API must not read as "defect no longer reproduces"; the
    runner reports the row as retired and no verdict applies.
    """

    def context() -> ProbeContext:
        def body(status: int) -> RecordedResponse:
            envelope = {"paging": {"page": 1, "size": 100, "totalSize": 0}}
            return _response(json.dumps(envelope).encode(), status=status)

        return ProbeContext(
            client=cast(
                RecordingClient,
                _StubClient(
                    {
                        "ukrigtr.comma-facet.raw.comma": body(410),
                        "ukrigtr.comma-facet.raw.repeated": body(200),
                    }
                ),
            ),
            credentials={},
            api="ukrigtr",
        )

    observed = asyncio.run(_comma_facet_raw(context()))
    assert observed.retired is True
    assert observed.reproduced is None
    assert observed.details["status"] == 410

    probe = TargetedProbe(
        probe_id="ukrigtr.comma-facet",
        api="ukrigtr",
        description="comma-joined facet values read as one literal",
        raw=_comma_facet_raw,
        client=_comma_facet_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    )
    row = asyncio.run(_run_targeted(probe, context()))
    assert row["raw_outcome"] == "retired"
    assert row["reason"] == "api_retired_410"
    assert row["reproduced"] is None
    assert row["matched_expectations"] is None
