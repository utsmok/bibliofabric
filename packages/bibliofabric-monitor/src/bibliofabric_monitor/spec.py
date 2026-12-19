"""Spec contract types for the monitor.

A spec module under ``bibliofabric_monitor/specs/<api>.py`` exposes
``BATTERY: ApiBattery`` and ``TARGETED: list[TargetedProbe]``. The types here
are the stable contract between spec modules and the runner; see the package
README for the authoring template.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from bibliofabric_monitor.transport import RecordedResponse, RecordingClient


class Probe(StrEnum):
    """The six uniform battery probes.

    P1 sends an invalid value for a typed filter (a date, year, number,
    boolean, or enum), never for a free-text filter: zero hits for an unknown
    string is a correct answer there. P2 misspells a real filter key. P3
    requests about ten times the documented maximum page size, on a query
    whose total is larger than the request. P4 pages past the documented
    window. P5 looks up a syntactically valid ID that does not exist, on a
    by-ID route. P6 reads the quota signalling headers of an ordinary 200
    response; it is descriptive only.
    """

    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"
    P5 = "P5"
    P6 = "P6"


class ErrorConvention(StrEnum):
    """How an API reports errors.

    OAI_PMH, SRU, GRAPHQL, and SPARQL errors inside an HTTP 200 body are the
    protocol's own standard mechanism and count as conformant. AD_HOC_BODY
    errors inside a 200 body are the provider's private signal and classify
    as BODY_SIGNALLED. HTTP_STATUS is the plain REST convention.
    """

    HTTP_STATUS = "http_status"
    OAI_PMH = "oai_pmh"
    SRU = "sru"
    GRAPHQL = "graphql"
    SPARQL = "sparql"
    AD_HOC_BODY = "ad_hoc_body"

    @property
    def is_native_200(self) -> bool:
        """Return True when an error inside a 200 body is protocol-native."""
        return self in _NATIVE_200_CONVENTIONS


_NATIVE_200_CONVENTIONS = frozenset(
    {
        ErrorConvention.OAI_PMH,
        ErrorConvention.SRU,
        ErrorConvention.GRAPHQL,
        ErrorConvention.SPARQL,
    }
)


class ClientOutcome(StrEnum):
    """What the bibliofabric call did with the same request.

    CLIENT_GUARDED means the client raised before sending, for example a
    ConfigurationError. CLIENT_RAISED means a bibliofabric exception came
    from the response. CLIENT_RETURNED_CORRECT and CLIENT_RETURNED_SILENT
    distinguish a result consistent with the live API from one consistent
    with the silent upstream failure. CLIENT_ERROR_UNTYPED is a non-
    bibliofabric exception, which is a library bug. CLIENT_NA means the case
    has no client call.
    """

    CLIENT_GUARDED = "client_guarded"
    CLIENT_RAISED = "client_raised"
    CLIENT_RETURNED_CORRECT = "client_returned_correct"
    CLIENT_RETURNED_SILENT = "client_returned_silent"
    CLIENT_ERROR_UNTYPED = "client_error_untyped"
    CLIENT_NA = "client_na"


@dataclass(frozen=True)
class Req:
    """One bare HTTP request the runner should send."""

    url: str
    method: str = "GET"
    params: dict[str, str] = field(default_factory=dict)
    headers: dict[str, str] = field(default_factory=dict)
    json: Any = None
    data: Mapping[str, str] | None = None


@dataclass(frozen=True)
class AuthResult:
    """Extra params and headers the runner merges into every bare request."""

    params: dict[str, str] = field(default_factory=dict)
    headers: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Observation:
    """Raw-mode result of a targeted probe.

    ``retired`` marks a probe whose control request proved the API itself
    is gone (HTTP 410 or an unreachable endpoint): the defect verdict is
    meaningless and the runner reports the row as retired instead of
    not-reproduced.
    """

    reproduced: bool | None
    details: dict[str, Any] = field(default_factory=dict)
    retired: bool = False


@dataclass(frozen=True)
class ClientObservation:
    """Client-mode result: what the bibliofabric call returned."""

    count: int | None
    ids: list[str] = field(default_factory=list)
    note: str | None = None
    returned_count: int | None = None
    returned_silent: bool | None = None


@dataclass
class ProbeContext:
    """Everything a probe callable needs to run.

    ``client`` records and rate limits every request it sends, so probes can
    send several requests and each one lands in ``requests.jsonl``.
    """

    client: RecordingClient
    credentials: Mapping[str, str]
    api: str


Extractor = Callable[["RecordedResponse"], Any]
AuthCallable = Callable[[Mapping[str, str]], AuthResult | None]
ClientCallable = Callable[[ProbeContext], Awaitable[ClientObservation]]


@dataclass
class ApiBattery:
    """The uniform six-probe battery for one API.

    ``count``, ``ids``, ``native_error``, ``echoed_page_size``, and
    ``has_next_link`` are extractors over a recorded response.
    ``native_error`` returns the error string the body itself reports, if
    any: the protocol-native error for native conventions, or the ad hoc
    error field otherwise. ``has_next_link`` reports whether the response
    points at a next page (a next link, cursor, or page marker).

    ``auth`` builds extra params and headers from the credentials mapping,
    or is None for open APIs. ``license_allows_excerpt`` is True only for
    CC0 sources; it gates the 500-byte body excerpts in ``requests.jsonl``.
    """

    api: str
    error_convention: ErrorConvention
    count: Extractor
    ids: Extractor
    native_error: Extractor
    echoed_page_size: Extractor
    has_next_link: Extractor
    cases: list[BatteryCase]
    auth: AuthCallable | None = None
    min_interval: float = 1.0
    license_allows_excerpt: bool = False
    follow_redirects: bool = False
    returned_count: Extractor | None = None


@dataclass
class BatteryCase:
    """One probe of the battery for one API.

    ``baselines`` names the reference requests the runner sends first, for
    example ``unfiltered``, ``filtered``, ``first_page``, or
    ``last_in_window_page``; the classifier compares the probe response
    against their extracted counts and IDs. ``na_reason`` marks a probe that
    does not apply to this API, for example no by-ID route for P5.
    ``client_call`` performs the equivalent call through bibliofabric and
    returns a :class:`ClientObservation`, or is None.
    """

    probe: Probe
    request: Req
    baselines: dict[str, Req] = field(default_factory=dict)
    requested_size: int | None = None
    documented_max: int | None = None
    window: int | None = None
    #: The HTTP status this API reliably answers for the probe request
    #: when that status would otherwise classify as inconclusive (a 5xx
    #: where another API answers 4xx, for example). The classifier records
    #: the documented answer instead of a nightly inconclusive; any other
    #: status still surfaces as a change.
    expected_status: int | None = None
    na_reason: str | None = None
    client_call: ClientCallable | None = None
    expected_client_outcome: ClientOutcome | None = None
    notes: str | None = None


@dataclass
class TargetedProbe:
    """A reproduction probe for one documented defect of one API.

    ``probe_id`` is ``<api>.<slug>`` and stable across runs so ``compare``
    can join runs. ``item_ids`` lists the codebook item IDs from the oa-paper
    ``data/coding/items.csv`` that this probe tests. ``raw`` runs the bare
    HTTP reproduction; ``client`` runs the equivalent bibliofabric call.
    ``repeats`` above 1 suits nondeterministic hosts; the runner reports a
    mixed outcome as inconclusive. ``intermittent`` marks a defect the
    upstream shows on some requests only, so the client call, a separate
    request, can see a different answer than the raw probe; ``compare`` then
    does not count a switch between a correct and a silent client return as
    a regression.
    """

    probe_id: str
    api: str
    description: str
    raw: Callable[[ProbeContext], Awaitable[Observation]]
    item_ids: list[str] = field(default_factory=list)
    expected_upstream_defect: str | None = None
    expected_client_outcome: ClientOutcome | None = None
    client: ClientCallable | None = None
    repeats: int = 1
    intermittent: bool = False


def _parse_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


#: Statuses that hide the answer body behind auth, quota, or access
#: trouble: a probe cannot read a verdict input from them.
UNOBSERVABLE_STATUSES = frozenset({401, 403, 429})

#: Server-side failures at or above this code hide the answer body too.
SERVER_ERROR_MIN = 500

#: Client-side rejections with which an API refuses a bad request out
#: loud. A targeted probe whose bad input is answered with one of these
#: can legitimately report the defect as absent.
LOUD_REJECTION_STATUSES = frozenset({400, 404, 422})


def status_unobserved(status: int) -> bool:
    """True when ``status`` means the answer body was not observed."""
    return status in UNOBSERVABLE_STATUSES or status >= SERVER_ERROR_MIN


def case_offset(case: BatteryCase) -> int | None:
    """Return the zero-based offset a paging probe asks for.

    Supports direct offset params (``offset``, ``start``, ``f``, ``from``,
    ``retstart``, JSON ``offset``), 1-based ``startRecord``, JSON:API
    ``page[number]``/``page[size]``, short ``p``/``s``, and ``page`` with
    common page-size parameter names (defaulting to 25). Some of these
    names double as date or filter parameters (``from``, ``start``, ``f``),
    so a candidate whose value is not an integer is skipped and the next
    candidate decides; a date value never reads as an offset.
    An integer ``continue`` is an offset too, as MediaWiki search uses it.
    """
    params = case.request.params
    for key in ("offset", "start", "f", "from", "retstart", "continue"):
        if key in params:
            offset = _parse_int(params.get(key))
            if offset is not None:
                return offset
    if isinstance(case.request.json, dict) and "offset" in case.request.json:
        return _parse_int(case.request.json.get("offset"))
    if "startRecord" in params:
        start_record = _parse_int(params.get("startRecord"))
        return max(0, start_record - 1) if start_record is not None else None
    if "page[number]" in params:
        page_num = _parse_int(params.get("page[number]"))
        if page_num is None:
            return None
        size = (
            _parse_int(
                params.get("page[size]")
                or params.get("page_size")
                or params.get("size")
            )
            or 25
        )
        return max(0, (page_num - 1) * size)
    if "page" in params:
        page = _parse_int(params.get("page"))
        if page is None:
            return None
        size = (
            _parse_int(
                params.get("per_page")
                or params.get("per-page")
                or params.get("page_size")
                or params.get("pageSize")
                or params.get("size")
                or params.get("rows")
            )
            or 25
        )
        return max(0, (page - 1) * size)
    if "p" in params:
        page_num = _parse_int(params.get("p"))
        if page_num is None:
            return None
        size = (
            _parse_int(params.get("s") or params.get("size") or params.get("rows"))
            or 25
        )
        return max(0, (page_num - 1) * size)
    return None
