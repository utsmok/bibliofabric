"""Pure classification of raw and client outcomes.

The classifier never touches the network: it reads a :class:`RawRecord`
that the runner fills from the recorded response and the battery
extractors, and returns a :class:`Classification`.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from bibliofabric_monitor.spec import (
    LOUD_REJECTION_STATUSES,
    ClientOutcome,
    ErrorConvention,
    Probe,
)

__all__ = [
    "ClientOutcome",
    "EQUAL_COUNT_TOLERANCE",
    "OVERLAP_THRESHOLD",
    "RawOutcome",
    "RawRecord",
    "SilentKind",
    "classify_raw",
    "client_returned",
    "detect_quota_headers",
]

#: A count within this relative difference of the unfiltered count counts as
#: equal to it (the 0.1 percent rule of the P1 and P2 definitions).
EQUAL_COUNT_TOLERANCE = 0.001

#: An ID overlap at or above this fraction classifies P4 as wrap or repeat.
OVERLAP_THRESHOLD = 0.5

#: Statuses the transport retries once; a final response with one of these
#: classifies as inconclusive.
_RETRYABLE_STATUSES = frozenset({429, 500, 502, 503, 504})
_INCONCLUSIVE_CLIENT_STATUSES = frozenset({401, 403, 429})
#: A P5 lookup of a missing id is answered out loud by 404 and 410, and
#: also by the loud rejections some APIs use instead (hkdir and
#: identifiersdotorg answer 400): the API said no, which is the
#: protocol-correct signal.
_P5_CONFORMANT_STATUSES = frozenset({404, 410}) | LOUD_REJECTION_STATUSES

#: Lower-case fragments of the kept body head that identify an anti-bot
#: challenge page. Anubis pages name Anubis only after the kept head, so
#: their title is the marker.
_CHALLENGE_MARKERS = (
    "not a bot",
    "anubis",
    "just a moment",
    "checking your browser",
    "are you a human",
    "ddos protection",
    "cf-chl",
)

_HTTP_OK = 200
_HTTP_NO_CONTENT = 204
_SUCCESS_MIN = 200
_SUCCESS_MAX = 299
_CLIENT_ERROR_MIN = 400
_SERVER_ERROR_MIN = 500


class RawOutcome(StrEnum):
    """Outcome vocabulary for one bare request.

    CONFORMANT_STATUS: the API signalled the problem with a 4xx status (for
    P5, 404 or 410 in particular, plus the loud 400 and 422 rejections some
    APIs answer a missing id with). CONFORMANT_NATIVE: a 2xx body carries a
    protocol-native error, for OAI-PMH, SRU, GraphQL, and SPARQL, or the
    protocol's standard not-found answer for P5. DOCUMENTED_STATUS: the
    answer carries the status the spec records as this API's stable known
    behavior for the probe, so the quirk is recorded instead of a nightly
    inconclusive. HONORED: the request was
    honored, for P3 a response with the requested size, for P4 new records,
    for P1 and P2 a count that differs from the baseline. BODY_SIGNALLED:
    an error inside a 200 body that is the provider's private signal, not
    the protocol's own. SIGNALLED_CLAMP: for P3 a clamp the response
    discloses through an echoed page size or a next link. SILENT: a failure
    with no visible signal; ``silent_kind`` names which one. For P6 the pair
    NO_QUOTA_SIGNAL and QUOTA_SIGNALLED is descriptive only. INCONCLUSIVE
    covers timeouts, 429, 5xx after one retry, and anything that fits no
    rule. NOT_APPLICABLE and SKIPPED carry a reason.
    """

    CONFORMANT_STATUS = "conformant_status"
    CONFORMANT_NATIVE = "conformant_native"
    DOCUMENTED_STATUS = "documented_status"
    HONORED = "honored"
    BODY_SIGNALLED = "body_signalled"
    SIGNALLED_CLAMP = "signalled_clamp"
    SILENT = "silent"
    NO_QUOTA_SIGNAL = "no_quota_signal"
    QUOTA_SIGNALLED = "quota_signalled"
    INCONCLUSIVE = "inconclusive"
    NOT_APPLICABLE = "not_applicable"
    SKIPPED = "skipped"


class SilentKind(StrEnum):
    """Which silent failure the SILENT outcome hides."""

    IGNORED_FILTER = "ignored_filter"
    FALSE_EMPTY = "false_empty"
    CLAMP = "clamp"
    WRAP = "wrap"
    REPEAT = "repeat"
    EMPTY_PAST_WINDOW = "empty_past_window"
    EMPTY_LOOKUP = "empty_lookup"


def detect_quota_headers(headers: Mapping[str, str]) -> list[str]:
    """Return the quota-signalling header names present, original casing kept.

    Matches the IETF draft names (``RateLimit`` and ``RateLimit-Policy``,
    ``RateLimit-Limit``/``-Remaining``/``-Reset``), the two legacy families
    ``X-RateLimit-*`` and ``X-Rate-Limit-*``, and ``Retry-After``. Header
    names compare case-insensitively with dashes removed.
    """
    found: list[str] = []
    for name in headers:
        lowered = name.lower().replace("-", "")
        if lowered.startswith(("ratelimit", "xratelimit")) or lowered == "retryafter":
            found.append(name)
    return found


@dataclass(frozen=True)
class Classification:
    """The classified outcome of one probe run."""

    outcome: RawOutcome
    silent_kind: SilentKind | None = None
    reason: str | None = None
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RawRecord:
    """Everything the classifier may read about one battery case run.

    ``body_error`` is the battery's ``native_error`` extractor result: the
    error the body itself reports, protocol-native or ad hoc. ``count`` is
    both the extracted count and the response's reported total.
    """

    probe: Probe
    error_convention: ErrorConvention
    status_code: int = 0
    body_error: str | None = None
    count: int | None = None
    returned_count: int | None = None
    ids: list[str] = field(default_factory=list)
    echoed_page_size: int | None = None
    has_next_link: bool = False
    quota_header_names: list[str] = field(default_factory=list)
    transport_problem: str | None = None
    baseline_problems: dict[str, str] = field(default_factory=dict)
    content_type: str | None = None
    body_head: str | None = None
    warnings_text: str | None = None
    na_reason: str | None = None
    skipped_reason: str | None = None
    requested_size: int | None = None
    documented_max: int | None = None
    window: int | None = None
    expected_status: int | None = None
    offset: int | None = None
    unfiltered_count: int | None = None
    filtered_count: int | None = None
    first_page_ids: list[str] = field(default_factory=list)
    last_in_window_ids: list[str] = field(default_factory=list)


def _relative_diff(a: int, b: int) -> float:
    if b == 0:
        return 0.0 if a == 0 else float("inf")
    return abs(a - b) / b


def _overlap(probe_ids: list[str], baseline_ids: list[str]) -> float:
    """Return the overlap fraction of two ID lists under set semantics."""
    if not baseline_ids or not probe_ids:
        return 0.0
    common = len(set(probe_ids) & set(baseline_ids))
    return common / len(set(baseline_ids))


def classify_raw(record: RawRecord) -> Classification:
    """Classify one recorded response against the probe rules.

    The checks run in a fixed order: skip and not-applicable markers, then
    a match against the case's documented expected status, then transport
    problems, then P6, then transport-class statuses and status and body
    errors, then the per-probe 2xx rules. Anything that fits no rule is
    INCONCLUSIVE with a reason.
    """
    early = _classify_early(record)
    if early is not None:
        return early
    rules = {
        Probe.P1: _classify_p1,
        Probe.P2: _classify_p2,
        Probe.P3: _classify_p3,
        Probe.P4: _classify_p4,
        Probe.P5: _classify_p5,
    }
    handler = rules.get(record.probe)
    if handler is None:  # pragma: no cover - every Probe has a handler
        return Classification(RawOutcome.INCONCLUSIVE, reason="no_rule")
    return handler(record)


def _classify_status(record: RawRecord) -> Classification | None:
    if (
        record.status_code in _RETRYABLE_STATUSES
        or record.status_code in _INCONCLUSIVE_CLIENT_STATUSES
        or record.status_code >= _SERVER_ERROR_MIN
    ):
        return Classification(
            RawOutcome.INCONCLUSIVE,
            reason=f"transport_status_{record.status_code}",
            details={"status_code": record.status_code},
        )
    if record.status_code >= _CLIENT_ERROR_MIN:
        if (
            record.probe is Probe.P5
            and record.status_code not in _P5_CONFORMANT_STATUSES
        ):
            return Classification(
                RawOutcome.INCONCLUSIVE,
                reason=f"p5_non_not_found_status_{record.status_code}",
                details={"status_code": record.status_code},
            )
        return Classification(
            RawOutcome.CONFORMANT_STATUS,
            details={"status_code": record.status_code},
        )
    if record.status_code < _SUCCESS_MIN or record.status_code > _SUCCESS_MAX:
        return Classification(
            RawOutcome.INCONCLUSIVE,
            reason=f"unexpected_status_{record.status_code}",
        )
    return None


def _classify_early(record: RawRecord) -> Classification | None:
    """Run the shared checks that precede the per-probe 2xx rules."""
    if record.skipped_reason is not None:
        return Classification(RawOutcome.SKIPPED, reason=record.skipped_reason)
    if record.na_reason is not None:
        return Classification(RawOutcome.NOT_APPLICABLE, reason=record.na_reason)
    if (
        record.expected_status is not None
        and record.status_code == record.expected_status
    ):
        # The spec records this status as the API's stable answer (for
        # example lobidgnd's documented 500 where 404 is the norm), so the
        # after-retry transport problem is the quirk itself, not a failure
        # to observe it. Any other 5xx stays inconclusive.
        return Classification(
            RawOutcome.DOCUMENTED_STATUS,
            details={
                "status_code": record.status_code,
                "expected_status": record.expected_status,
            },
        )
    if record.transport_problem is not None:
        return Classification(RawOutcome.INCONCLUSIVE, reason=record.transport_problem)
    if record.probe is Probe.P6:
        return _classify_p6(record)
    status_class = _classify_status(record)
    if status_class is not None:
        return status_class
    challenge = _challenge_page(record)
    if challenge is not None:
        return challenge
    if record.body_error is None:
        return None
    if record.error_convention.is_native_200:
        return Classification(
            RawOutcome.CONFORMANT_NATIVE, details={"body_error": record.body_error}
        )
    return Classification(
        RawOutcome.BODY_SIGNALLED, details={"body_error": record.body_error}
    )


def _challenge_page(record: RawRecord) -> Classification | None:
    """Detect an anti-bot interstitial answered where an API body was expected.

    A 2xx body whose head names a known bot challenge is not an API answer:
    the probe result is inconclusive and must not count as a detection. The
    content type alone does not decide, because some documented read paths
    serve HTML tables. P6 is exempt; its own handler already rejects odd
    statuses.
    """
    if record.probe is Probe.P6:
        return None
    head = (record.body_head or "").lower()
    if not any(marker in head for marker in _CHALLENGE_MARKERS):
        return None
    return Classification(
        RawOutcome.INCONCLUSIVE,
        reason="challenge_page",
        details={"content_type": record.content_type},
    )


def _classify_p6(record: RawRecord) -> Classification:
    if record.status_code != _HTTP_OK:
        return Classification(
            RawOutcome.INCONCLUSIVE, reason=f"p6_request_status_{record.status_code}"
        )
    if record.quota_header_names:
        return Classification(
            RawOutcome.QUOTA_SIGNALLED,
            details={"headers": record.quota_header_names},
        )
    return Classification(RawOutcome.NO_QUOTA_SIGNAL)


def _classify_p1(record: RawRecord) -> Classification:
    if record.count is None:
        return Classification(RawOutcome.INCONCLUSIVE, reason="p1_no_count")
    if record.count == 0:
        return Classification(RawOutcome.SILENT, SilentKind.FALSE_EMPTY)
    if record.unfiltered_count is None:
        return Classification(
            RawOutcome.INCONCLUSIVE,
            reason=record.baseline_problems.get("unfiltered")
            or "p1_missing_unfiltered_baseline",
        )
    if _relative_diff(record.count, record.unfiltered_count) <= EQUAL_COUNT_TOLERANCE:
        return Classification(
            RawOutcome.SILENT,
            SilentKind.IGNORED_FILTER,
            details={
                "count": record.count,
                "unfiltered_count": record.unfiltered_count,
            },
        )
    if record.count > record.unfiltered_count:
        # A filter can only narrow; a larger total means the two answers
        # came from copies of the index that disagree.
        return Classification(
            RawOutcome.INCONCLUSIVE,
            reason="p1_count_above_unfiltered",
            details={
                "count": record.count,
                "unfiltered_count": record.unfiltered_count,
            },
        )
    return Classification(
        RawOutcome.HONORED,
        details={"count": record.count, "unfiltered_count": record.unfiltered_count},
    )


def _classify_p2(record: RawRecord) -> Classification:
    if record.count is None:
        return Classification(RawOutcome.INCONCLUSIVE, reason="p2_no_count")
    if (
        record.unfiltered_count is not None
        and _relative_diff(record.count, record.unfiltered_count)
        <= EQUAL_COUNT_TOLERANCE
    ):
        return Classification(
            RawOutcome.SILENT,
            SilentKind.IGNORED_FILTER,
            details={
                "count": record.count,
                "unfiltered_count": record.unfiltered_count,
            },
        )
    if record.filtered_count is not None and record.count == record.filtered_count:
        return Classification(
            RawOutcome.INCONCLUSIVE,
            reason="autocorrected",
            details={"count": record.count, "filtered_count": record.filtered_count},
        )
    if record.unfiltered_count is None:
        return Classification(
            RawOutcome.INCONCLUSIVE,
            reason=record.baseline_problems.get("unfiltered")
            or "p2_missing_unfiltered_baseline",
        )
    return Classification(
        RawOutcome.INCONCLUSIVE, reason="p2_count_matches_neither_baseline"
    )


def _classify_p3(record: RawRecord) -> Classification:
    requested = record.requested_size
    actual = (
        record.returned_count
        if record.returned_count is not None
        else (len(record.ids) if record.ids else record.count)
    )
    if actual is None or requested is None:
        return Classification(RawOutcome.INCONCLUSIVE, reason="p3_missing_numbers")
    if actual >= requested:
        return Classification(
            RawOutcome.HONORED,
            details={
                "count": record.count,
                "returned_count": actual,
                "requested_size": requested,
            },
        )
    echoed = record.echoed_page_size
    signalled = (echoed is not None and echoed < requested) or record.has_next_link
    if not signalled and _warnings_mention_clamp(record):
        return Classification(
            RawOutcome.SIGNALLED_CLAMP,
            details={
                "count": record.count,
                "returned_count": actual,
                "requested_size": requested,
                "warnings": record.warnings_text,
            },
        )
    if signalled:
        return Classification(
            RawOutcome.SIGNALLED_CLAMP,
            details={
                "count": record.count,
                "returned_count": actual,
                "requested_size": requested,
                "echoed_page_size": echoed,
                "has_next_link": record.has_next_link,
            },
        )
    return Classification(
        RawOutcome.SILENT,
        SilentKind.CLAMP,
        details={
            "count": record.count,
            "returned_count": actual,
            "requested_size": requested,
            "echoed_page_size": echoed,
        },
    )


#: A warning counts as a clamp disclosure only when its text names a size
#: context and no throughput quota: rate-limit and quota texts carry "limit"
#: and the requested number but say nothing about the page size.
_THROUGHPUT_MARKERS = (
    "rate limit",
    "rate_limit",
    "ratelimit",
    "too many requests",
    "per hour",
    "per day",
    "per minute",
    "per second",
    "quota",
    "throttl",
    "have used",
    "remaining",
)
_SIZE_CONTEXT_WORDS = (
    "parameter",
    "max",
    "size",
    "limit",
    "capped",
    "clamped",
    "restricted",
    "at most",
    "treated as",
    "must be between",
    "truncated",
)


def _warnings_mention_clamp(record: RawRecord) -> bool:
    """True when a top-level ``warnings`` element reports the size clamp.

    The text must contain the requested size or the documented maximum as a
    whole number (``"50"`` inside ``"1500"`` does not count) and must name a
    size context: one of parameter, max, size, limit, capped, clamped,
    restricted, at most, treated as, must be between, truncated. A text that
    names a throughput quota (a rate limit, too many requests, per hour, per
    day, a quota, throttling, used, remaining) is never a disclosure.
    """
    text = record.warnings_text
    if not text:
        return False
    values = [
        value
        for value in (record.requested_size, record.documented_max)
        if value is not None
    ]
    if not any(
        re.search(rf"(?<![\d.]){value}(?![\d.])", text) is not None for value in values
    ):
        return False
    lowered = text.lower()
    if any(marker in lowered for marker in _THROUGHPUT_MARKERS):
        return False
    return any(word in lowered for word in _SIZE_CONTEXT_WORDS)


def _classify_p4(record: RawRecord) -> Classification:
    if not record.ids:
        # A documented past-window cap answers an empty page without an
        # error (MediaWiki continuation stops at its window): not silent,
        # not a reported total.
        if (
            record.window is not None
            and record.offset is not None
            and record.offset >= record.window
            and not record.count
        ):
            return Classification(
                RawOutcome.HONORED,
                reason="p4_empty_page_past_documented_window",
                details={"offset": record.offset, "window": record.window},
            )
        # A count of 0 on an empty page is the page length, not a reported
        # total, and a reported total of 0 would mean the baselines were
        # empty as well.
        total = record.count
        if not total:
            return Classification(
                RawOutcome.INCONCLUSIVE,
                reason="p4_no_ids_no_total",
                details={"offset": record.offset, "reported_total": total},
            )
        if record.offset is None:
            return Classification(
                RawOutcome.INCONCLUSIVE,
                reason="p4_no_ids_no_offset",
                details={"reported_total": total},
            )
        if total > record.offset:
            return Classification(
                RawOutcome.SILENT,
                SilentKind.EMPTY_PAST_WINDOW,
                details={"offset": record.offset, "reported_total": total},
            )
        return Classification(
            RawOutcome.HONORED,
            details={"offset": record.offset, "reported_total": total},
        )
    first = _overlap(record.ids, record.first_page_ids)
    if first >= OVERLAP_THRESHOLD:
        return Classification(
            RawOutcome.SILENT, SilentKind.WRAP, details={"overlap_first_page": first}
        )
    last = _overlap(record.ids, record.last_in_window_ids)
    if last >= OVERLAP_THRESHOLD:
        return Classification(
            RawOutcome.SILENT, SilentKind.REPEAT, details={"overlap_last_page": last}
        )
    # An overlap of zero against a baseline that is missing proves nothing,
    # so the honoured verdict needs both baselines present and non-empty.
    missing = [
        name
        for name in ("first_page", "last_in_window_page")
        if name in record.baseline_problems
    ]
    if missing:
        return Classification(
            RawOutcome.INCONCLUSIVE,
            reason=record.baseline_problems[missing[0]],
            details={"missing_baselines": missing},
        )
    if not record.first_page_ids or not record.last_in_window_ids:
        return Classification(RawOutcome.INCONCLUSIVE, reason="p4_baseline_without_ids")
    return Classification(
        RawOutcome.HONORED,
        details={"new_ids": len(set(record.ids)), "overlap_first_page": first},
    )


def _classify_p5(record: RawRecord) -> Classification:
    """P5: a 2xx empty or null answer with no error is a silent empty lookup.

    A 2xx that returns a real record means the test ID exists, which is a
    spec problem, not an API verdict, so it classifies as inconclusive.
    """
    if record.count == 0 or (
        record.status_code == _HTTP_NO_CONTENT
        and record.count is None
        and not record.ids
    ):
        return Classification(RawOutcome.SILENT, SilentKind.EMPTY_LOOKUP)
    if record.count is None and not record.ids:
        return Classification(
            RawOutcome.INCONCLUSIVE,
            reason="p5_no_count",
            details={
                "status_code": record.status_code,
                "count": record.count,
                "ids": len(record.ids),
            },
        )
    return Classification(
        RawOutcome.INCONCLUSIVE,
        reason="lookup_found_record",
        details={
            "status_code": record.status_code,
            "count": record.count,
            "ids": len(record.ids),
        },
    )


def client_returned(
    record: RawRecord,
    classification: Classification,
    obs_count: int | None,
    obs_returned_count: int | None = None,
    *,
    client_silent: bool | None = None,
) -> ClientOutcome:
    """Classify a client call that returned instead of raising.

    When the raw outcome was silent, explicit ``client_silent`` wins if given;
    otherwise P3 compares returned counts and other probes compare ``obs_count``
    against ``record.count`` within ``EQUAL_COUNT_TOLERANCE``. For every other
    raw outcome a returned observation is CORRECT.
    """
    if classification.outcome is not RawOutcome.SILENT:
        return ClientOutcome.CLIENT_RETURNED_CORRECT
    if client_silent is True:
        return ClientOutcome.CLIENT_RETURNED_SILENT
    if client_silent is False:
        return ClientOutcome.CLIENT_RETURNED_CORRECT
    if record.probe is Probe.P3:
        raw_actual = (
            record.returned_count
            if record.returned_count is not None
            else (len(record.ids) if record.ids else record.count)
        )
        client_actual = (
            obs_returned_count if obs_returned_count is not None else obs_count
        )
        if (
            client_actual is not None
            and raw_actual is not None
            and client_actual == raw_actual
        ):
            return ClientOutcome.CLIENT_RETURNED_SILENT
        return ClientOutcome.CLIENT_RETURNED_CORRECT
    if (
        obs_count is not None
        and record.count is not None
        and _relative_diff(obs_count, record.count) <= EQUAL_COUNT_TOLERANCE
    ):
        return ClientOutcome.CLIENT_RETURNED_SILENT
    return ClientOutcome.CLIENT_RETURNED_CORRECT
