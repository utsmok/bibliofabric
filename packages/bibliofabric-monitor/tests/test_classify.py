"""Unit tests for the pure classifier; no network access."""

from typing import Any

from bibliofabric_monitor.classify import (
    Classification,
    RawOutcome,
    RawRecord,
    SilentKind,
    classify_raw,
    client_returned,
    detect_quota_headers,
)
from bibliofabric_monitor.spec import ClientOutcome, ErrorConvention, Probe
from bibliofabric_monitor.specs.internetarchivescholar import BATTERY as IAS_BATTERY
from bibliofabric_monitor.transport import RecordedResponse


def record(probe: Probe, **kwargs: Any) -> RawRecord:
    """Build a RawRecord with the plain REST convention by default."""
    return RawRecord(
        probe=probe,
        error_convention=kwargs.pop("error_convention", ErrorConvention.HTTP_STATUS),
        **kwargs,
    )


def test_p1_equal_to_unfiltered_is_ignored_filter() -> None:
    result = classify_raw(
        record(Probe.P1, status_code=200, count=1000, unfiltered_count=1000)
    )
    assert result.outcome is RawOutcome.SILENT
    assert result.silent_kind is SilentKind.IGNORED_FILTER


def test_p1_within_tolerance_counts_as_ignored_filter() -> None:
    result = classify_raw(
        record(Probe.P1, status_code=200, count=1000, unfiltered_count=1001)
    )
    assert result.silent_kind is SilentKind.IGNORED_FILTER


def test_p1_zero_is_false_empty() -> None:
    result = classify_raw(
        record(Probe.P1, status_code=200, count=0, unfiltered_count=500)
    )
    assert result.silent_kind is SilentKind.FALSE_EMPTY


def test_p1_smaller_count_is_honored() -> None:
    result = classify_raw(
        record(Probe.P1, status_code=200, count=17, unfiltered_count=1000)
    )
    assert result.outcome is RawOutcome.HONORED


def test_p1_count_above_unfiltered_is_inconclusive() -> None:
    """A filter can only narrow; DataCite answered 145.5 million against an
    unfiltered 92.2 million on 2026-12-30 and read as honored."""
    result = classify_raw(
        record(
            Probe.P1,
            status_code=200,
            count=145_504_070,
            unfiltered_count=92_157_215,
        )
    )
    assert result.outcome is RawOutcome.INCONCLUSIVE
    assert result.reason == "p1_count_above_unfiltered"


def test_p1_without_baseline_is_inconclusive() -> None:
    result = classify_raw(record(Probe.P1, status_code=200, count=17))
    assert result.outcome is RawOutcome.INCONCLUSIVE


def test_p2_equal_to_unfiltered_is_ignored_filter() -> None:
    result = classify_raw(
        record(
            Probe.P2,
            status_code=200,
            count=800,
            unfiltered_count=800,
            filtered_count=42,
        )
    )
    assert result.silent_kind is SilentKind.IGNORED_FILTER


def test_p2_equal_to_filtered_is_autocorrected_inconclusive() -> None:
    result = classify_raw(
        record(
            Probe.P2, status_code=200, count=42, unfiltered_count=800, filtered_count=42
        )
    )
    assert result.outcome is RawOutcome.INCONCLUSIVE
    assert result.reason == "autocorrected"


def test_p2_matching_neither_is_inconclusive() -> None:
    result = classify_raw(
        record(
            Probe.P2, status_code=200, count=99, unfiltered_count=800, filtered_count=42
        )
    )
    assert result.outcome is RawOutcome.INCONCLUSIVE


def test_p3_full_page_is_honored() -> None:
    result = classify_raw(
        record(Probe.P3, status_code=200, count=10000, requested_size=10000)
    )
    assert result.outcome is RawOutcome.HONORED


def test_p3_clamp_with_echo_is_signalled() -> None:
    result = classify_raw(
        record(
            Probe.P3,
            status_code=200,
            count=100,
            requested_size=1000,
            echoed_page_size=100,
        )
    )
    assert result.outcome is RawOutcome.SIGNALLED_CLAMP


def test_p3_clamp_with_next_link_is_signalled() -> None:
    result = classify_raw(
        record(
            Probe.P3,
            status_code=200,
            count=100,
            requested_size=1000,
            has_next_link=True,
        )
    )
    assert result.outcome is RawOutcome.SIGNALLED_CLAMP


def test_p3_clamp_without_echo_is_silent() -> None:
    result = classify_raw(
        record(Probe.P3, status_code=200, count=100, requested_size=1000)
    )
    assert result.silent_kind is SilentKind.CLAMP


def test_p4_overlap_with_first_page_is_wrap() -> None:
    result = classify_raw(
        record(
            Probe.P4,
            status_code=200,
            ids=["a", "b", "c"],
            first_page_ids=["a", "b", "c", "d"],
        )
    )
    assert result.silent_kind is SilentKind.WRAP


def test_p4_overlap_with_last_page_is_repeat() -> None:
    result = classify_raw(
        record(
            Probe.P4,
            status_code=200,
            ids=["x", "y", "z"],
            first_page_ids=["a", "b"],
            last_in_window_ids=["x", "y", "z", "w"],
        )
    )
    assert result.silent_kind is SilentKind.REPEAT


def test_p4_empty_with_total_exceeding_offset_is_empty_past_window() -> None:
    result = classify_raw(
        record(Probe.P4, status_code=200, ids=[], count=500000, offset=20000)
    )
    assert result.silent_kind is SilentKind.EMPTY_PAST_WINDOW


def test_p4_empty_with_small_total_is_honored() -> None:
    result = classify_raw(
        record(Probe.P4, status_code=200, ids=[], count=30, offset=50)
    )
    assert result.outcome is RawOutcome.HONORED


def test_p4_new_ids_is_honored() -> None:
    result = classify_raw(
        record(
            Probe.P4,
            status_code=200,
            ids=["n1", "n2"],
            first_page_ids=["a", "b"],
            last_in_window_ids=["y", "z"],
        )
    )
    assert result.outcome is RawOutcome.HONORED


def test_p5_empty_is_empty_lookup() -> None:
    result = classify_raw(record(Probe.P5, status_code=200, count=0))
    assert result.silent_kind is SilentKind.EMPTY_LOOKUP


def test_p5_records_for_missing_id_is_inconclusive() -> None:
    result = classify_raw(record(Probe.P5, status_code=200, count=3))
    assert result.outcome is RawOutcome.INCONCLUSIVE
    assert result.reason == "lookup_found_record"
    assert result.details["status_code"] == 200


def test_p5_2xx_record_without_count_is_inconclusive() -> None:
    """A single-record 200 body carries no count; the ID existing is a spec error."""
    result = classify_raw(record(Probe.P5, status_code=200, ids=["W2741809807"]))
    assert result.outcome is RawOutcome.INCONCLUSIVE
    assert result.reason == "lookup_found_record"


def test_p5_204_without_count_is_empty_lookup() -> None:
    result = classify_raw(record(Probe.P5, status_code=204, count=None, ids=[]))
    assert result.outcome is RawOutcome.SILENT
    assert result.silent_kind is SilentKind.EMPTY_LOOKUP


def test_p5_204_with_zero_count_is_empty_lookup() -> None:
    result = classify_raw(record(Probe.P5, status_code=204, count=0, ids=[]))
    assert result.outcome is RawOutcome.SILENT
    assert result.silent_kind is SilentKind.EMPTY_LOOKUP


def test_p5_200_without_count_or_ids_is_inconclusive_no_count() -> None:
    result = classify_raw(record(Probe.P5, status_code=200, count=None, ids=[]))
    assert result.outcome is RawOutcome.INCONCLUSIVE
    assert result.reason == "p5_no_count"
    assert result.details == {"status_code": 200, "count": None, "ids": 0}


def test_p6_quota_headers_are_listed() -> None:
    result = classify_raw(
        record(
            Probe.P6,
            status_code=200,
            quota_header_names=["X-RateLimit-Limit", "Retry-After"],
        )
    )
    assert result.outcome is RawOutcome.QUOTA_SIGNALLED
    assert result.details["headers"] == ["X-RateLimit-Limit", "Retry-After"]


def test_p6_without_headers_is_no_quota_signal() -> None:
    result = classify_raw(record(Probe.P6, status_code=200))
    assert result.outcome is RawOutcome.NO_QUOTA_SIGNAL


def test_p6_with_unexpected_status_is_inconclusive() -> None:
    result = classify_raw(record(Probe.P6, status_code=204))
    assert result.outcome is RawOutcome.INCONCLUSIVE


def test_not_found_status_is_conformant() -> None:
    result = classify_raw(record(Probe.P5, status_code=404))
    assert result.outcome is RawOutcome.CONFORMANT_STATUS


def test_rate_limit_and_server_error_statuses_are_inconclusive() -> None:
    for status in (429, 500, 503):
        result = classify_raw(record(Probe.P1, status_code=status))
        assert result.outcome is RawOutcome.INCONCLUSIVE
        assert result.reason == f"transport_status_{status}"


def test_transport_problem_is_inconclusive() -> None:
    result = classify_raw(record(Probe.P1, transport_problem="timeout"))
    assert result.outcome is RawOutcome.INCONCLUSIVE
    assert result.reason == "timeout"


def test_na_and_skip_markers_win_over_everything() -> None:
    result = classify_raw(record(Probe.P5, na_reason="no by-id route"))
    assert result.outcome is RawOutcome.NOT_APPLICABLE
    result = classify_raw(record(Probe.P5, skipped_reason="retired route"))
    assert result.outcome is RawOutcome.SKIPPED


def test_native_200_error_is_conformant_native() -> None:
    result = classify_raw(
        record(
            Probe.P1,
            error_convention=ErrorConvention.OAI_PMH,
            status_code=200,
            body_error="badArgument",
            count=0,
        )
    )
    assert result.outcome is RawOutcome.CONFORMANT_NATIVE


def test_ad_hoc_200_error_is_body_signalled() -> None:
    result = classify_raw(
        record(
            Probe.P1,
            error_convention=ErrorConvention.AD_HOC_BODY,
            status_code=200,
            body_error="invalid_query",
            count=0,
        )
    )
    assert result.outcome is RawOutcome.BODY_SIGNALLED


def test_quota_header_detection_matches_all_families() -> None:
    headers = {
        "RateLimit": "1;w=1",
        "RateLimit-Policy": "1;w=1",
        "RateLimit-Limit": "10",
        "x-rate-limit-reset": "60",
        "X-RateLimit-Remaining": "9",
        "Retry-After": "3",
        "Content-Type": "application/json",
        "Set-Cookie": "a=b",
    }
    found = detect_quota_headers(headers)
    lowered = {name.lower() for name in found}
    assert lowered == {
        "ratelimit",
        "ratelimit-policy",
        "ratelimit-limit",
        "x-rate-limit-reset",
        "x-ratelimit-remaining",
        "retry-after",
    }


def test_client_returned_matches_silent_count() -> None:
    raw = record(Probe.P3, status_code=200, count=100, requested_size=1000)
    classification = classify_raw(raw)
    assert (
        client_returned(raw, classification, 100)
        is ClientOutcome.CLIENT_RETURNED_SILENT
    )
    assert (
        client_returned(raw, classification, 1000)
        is ClientOutcome.CLIENT_RETURNED_CORRECT
    )


def test_client_returned_after_honored_is_correct() -> None:
    raw = record(Probe.P1, status_code=200, count=17, unfiltered_count=1000)
    classification = classify_raw(raw)
    assert (
        client_returned(raw, classification, 17)
        is ClientOutcome.CLIENT_RETURNED_CORRECT
    )


def test_auth_error_statuses_are_inconclusive() -> None:
    for status in (401, 403, 429):
        result = classify_raw(record(Probe.P1, status_code=status))
        assert result.outcome is RawOutcome.INCONCLUSIVE
        assert result.reason == f"transport_status_{status}"


def test_p5_accepts_loud_rejections_as_conformant_status() -> None:
    for status in (400, 404, 410, 422):
        result = classify_raw(record(Probe.P5, status_code=status))
        assert result.outcome is RawOutcome.CONFORMANT_STATUS, status
    bad = classify_raw(record(Probe.P5, status_code=409))
    assert bad.outcome is RawOutcome.INCONCLUSIVE
    assert bad.reason == "p5_non_not_found_status_409"


def test_expected_status_records_the_documented_answer() -> None:
    result = classify_raw(
        record(
            Probe.P5,
            status_code=500,
            transport_problem="status_500_after_retry",
            expected_status=500,
        )
    )
    assert result.outcome is RawOutcome.DOCUMENTED_STATUS
    assert result.details == {"status_code": 500, "expected_status": 500}


def test_unexpected_5xx_stays_inconclusive() -> None:
    for expected in (None, 404):
        result = classify_raw(
            record(
                Probe.P5,
                status_code=500,
                transport_problem="status_500_after_retry",
                expected_status=expected,
            )
        )
        assert result.outcome is RawOutcome.INCONCLUSIVE
        assert result.reason == "status_500_after_retry"


def test_p3_uses_returned_count_over_total_count() -> None:
    raw = record(
        Probe.P3,
        status_code=200,
        count=500000,
        returned_count=20,
        ids=[f"id-{i}" for i in range(20)],
        requested_size=1000,
    )
    classification = classify_raw(raw)
    assert classification.silent_kind is SilentKind.CLAMP
    assert (
        client_returned(raw, classification, obs_count=500000, obs_returned_count=20)
        is ClientOutcome.CLIENT_RETURNED_SILENT
    )
    assert (
        client_returned(raw, classification, obs_count=500000, obs_returned_count=25)
        is ClientOutcome.CLIENT_RETURNED_CORRECT
    )


def test_client_returned_honors_explicit_client_silent_override() -> None:
    raw = record(Probe.P1, status_code=200, count=None)
    classification = Classification(RawOutcome.SILENT, SilentKind.IGNORED_FILTER)
    assert (
        client_returned(raw, classification, None, client_silent=True)
        is ClientOutcome.CLIENT_RETURNED_SILENT
    )
    assert (
        client_returned(raw, classification, 0, client_silent=False)
        is ClientOutcome.CLIENT_RETURNED_CORRECT
    )


def test_internetarchivescholar_rate_limit_page_is_inconclusive() -> None:
    """The Archive-It HTML rate-limit page is not an API answer.

    The page carries no challenge marker, so the battery's extractors
    yield no count and the probes stay inconclusive on a datacenter
    anti-bot night instead of reporting a defect.
    """
    response = RecordedResponse(
        status_code=200,
        headers={"content-type": "text/html; charset=utf-8"},
        body=b"<html><body>Rate limit reached</body></html>",
        elapsed_ms=5,
        sha256="0" * 64,
        method="GET",
        url="https://scholar.archive.org/api/fatcat/v2/release/lookup",
        excerpt=None,
    )
    for case in IAS_BATTERY.cases:
        if case.probe is Probe.P6:
            continue  # descriptive only; it reads headers, not the body
        result = classify_raw(
            record(
                case.probe,
                error_convention=IAS_BATTERY.error_convention,
                status_code=response.status_code,
                content_type=response.headers["content-type"],
                body_head=response.head()[:500],
                body_error=IAS_BATTERY.native_error(response),
                count=IAS_BATTERY.count(response),
                ids=IAS_BATTERY.ids(response),
                returned_count=0,
                requested_size=case.requested_size,
                documented_max=case.documented_max,
                window=case.window,
                expected_status=case.expected_status,
            )
        )
        assert result.outcome is RawOutcome.INCONCLUSIVE, case.probe
