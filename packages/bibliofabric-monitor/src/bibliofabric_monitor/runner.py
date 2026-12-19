"""Runner: drives batteries and targeted probes and stores results.

One asyncio task per API, bounded by the concurrency semaphore; requests
within an API run sequentially at the battery's ``min_interval``. The runner
merges the battery's auth result into every bare request; targeted probe
callables merge auth themselves through their module's auth helper.
"""

import asyncio
import json
import logging
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from bibliofabric.exceptions import BibliofabricError, ConfigurationError
from bibliofabric_monitor.classify import (
    Classification,
    ClientOutcome,
    RawOutcome,
    RawRecord,
    classify_raw,
    client_returned,
    detect_quota_headers,
)
from bibliofabric_monitor.guard import SecretLeakError, scan_directory
from bibliofabric_monitor.redact import redact_text
from bibliofabric_monitor.registry import ApiSpec, discover, excluded_apis
from bibliofabric_monitor.spec import (
    ApiBattery,
    AuthResult,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
    case_offset,
)
from bibliofabric_monitor.storage import MONITOR_VERSION, RunStore, new_run_metadata
from bibliofabric_monitor.transport import (
    DEFAULT_MAX_REQUESTS_PER_API,
    RecordingClient,
    TransportOutcome,
    load_credentials,
)

logger = logging.getLogger(__name__)

_CLIENT_ERROR_MIN = 400


def user_agent(mailto: str | None) -> str:
    """Build the polite-pool User-Agent; the contact address is optional."""
    contact = f"mailto {mailto}; " if mailto else ""
    return (
        f"bibliofabric-monitor/{MONITOR_VERSION} (research contract monitor; "
        f"{contact}https://github.com/utsmok/bibliofabric; Python httpx)"
    )


@dataclass
class Baseline:
    """Extracted facts from one named baseline request."""

    count: int | None = None
    ids: list[str] = field(default_factory=list)


#: Cache key of one baseline request after the auth merge: method, URL,
#: params, request headers, and serialized body. Identical baselines across
#: battery cases are sent once per API.
BaselineKey = tuple[
    str,
    str,
    tuple[tuple[str, str], ...],
    tuple[tuple[str, str], ...],
    str,
]


@dataclass
class _CaseExecution:
    """One battery case's requests, sent but not yet classified."""

    battery: ApiBattery
    case: BatteryCase
    record: RawRecord
    outcome: TransportOutcome
    baselines: dict[str, Baseline]
    merged_baselines: dict[str, Req]
    merged_request: Req
    failed_baselines: dict[str, str]


def _safe(call: Any, response: Any) -> Any:
    """Run an extractor, turning a failure into a marked string."""
    try:
        return call(response)
    except Exception as error:
        return f"extractor_error:{type(error).__name__}"


def _is_marked(value: Any) -> bool:
    return isinstance(value, str) and value.startswith("extractor_error")


def _int_or_marked(value: Any) -> int | None:
    return value if isinstance(value, int) else None


class Runner:
    """Run batteries and targeted probes for a set of APIs."""

    def __init__(
        self,
        *,
        run_id: str,
        suite: str,
        out_dir: Path,
        env_path: Path,
        concurrency: int = 6,
        api_names: list[str] | None = None,
        max_requests_per_api: int | None = DEFAULT_MAX_REQUESTS_PER_API,
    ) -> None:
        self.run_id = run_id
        self.suite = suite
        self.store = RunStore(out_dir)
        self.concurrency = concurrency
        self.max_requests_per_api = max_requests_per_api
        self.credentials = load_credentials(env_path)
        subset = api_names is not None and api_names != ["all"]
        specs = discover(
            only=api_names if subset else None,
            credentials=self.credentials,
        )
        if subset:
            unknown = [name for name in api_names if name not in specs]
            if unknown:
                raise ValueError(f"unknown or excluded APIs: {', '.join(unknown)}")
            self.specs = {name: specs[name] for name in api_names}
        else:
            self.specs = specs
        self.excluded = excluded_apis(self.credentials)

    async def run(self) -> dict[str, Any]:
        """Run every selected API and return the summary payload."""
        meta = new_run_metadata(
            run_id=self.run_id,
            suite=self.suite,
            apis_requested=sorted(self.specs),
            included=sorted(self.specs),
            excluded=self.excluded,
            credentials_present=list(self.credentials),
            concurrency=self.concurrency,
            worktree=Path.cwd(),
        )
        self.store.write_run_metadata(meta)
        semaphore = asyncio.Semaphore(self.concurrency)

        async def bounded(spec: ApiSpec) -> list[dict[str, Any]]:
            async with semaphore:
                return await self._run_api(spec)

        rows: list[dict[str, Any]] = []
        for coro in asyncio.as_completed(
            [bounded(spec) for spec in self.specs.values()]
        ):
            api_rows = await coro
            for row in api_rows:
                self.store.append_result(row)
            rows.extend(api_rows)
        self.store.finish_run(meta)
        summary = build_summary(rows, self.run_id)
        self.store.write_summary(summary)
        self._scan_for_leaks()
        return summary

    def _scan_for_leaks(self) -> None:
        """Fail closed when a credential value reached the run directory.

        Runs at the end of every ``run`` invocation, local and CI, before
        the caller declares the run usable. The error names files and
        credential names, never values.
        """
        hits = scan_directory(self.store.out_dir, self.credentials)
        if hits:
            raise SecretLeakError(hits)

    async def _run_api(self, spec: ApiSpec) -> list[dict[str, Any]]:
        battery = spec.battery
        auth = battery.auth(self.credentials) if battery.auth is not None else None
        client = RecordingClient(
            api=spec.name,
            min_interval=battery.min_interval,
            raw_dir=self.store.raw_dir,
            sink=self.store.append_request,
            user_agent=user_agent(self.credentials.get("MONITOR_MAILTO")),
            license_allows_excerpt=battery.license_allows_excerpt,
            follow_redirects=battery.follow_redirects,
            max_requests_per_api=self.max_requests_per_api,
        )
        context = ProbeContext(
            client=client, credentials=self.credentials, api=spec.name
        )
        baseline_cache: dict[BaselineKey, tuple[Baseline, str | None]] = {}
        try:
            rows: list[dict[str, Any]] = []
            if self.suite in ("battery", "all"):
                executions = [
                    await self._execute_case(
                        battery, case, client, auth, baseline_cache
                    )
                    for case in battery.cases
                ]
                _repair_missing_baselines(battery, executions)
                rows.extend(
                    [
                        await self._finish_case(execution, context)
                        for execution in executions
                    ]
                )
            if self.suite in ("targeted", "all"):
                rows.extend(
                    [await _run_targeted(probe, context) for probe in spec.targeted]
                )
            return rows
        except Exception as error:
            logger.error(
                "api %s crashed: %s: %s",
                spec.name,
                type(error).__name__,
                redact_text(str(error)),
            )
            return [
                {
                    "api": spec.name,
                    "kind": "api_crash",
                    "probe": "api_crash",
                    "raw_outcome": RawOutcome.INCONCLUSIVE.value,
                    "reason": f"api_crash_{type(error).__name__}",
                }
            ]
        finally:
            await client.aclose()

    async def _execute_case(
        self,
        battery: ApiBattery,
        case: BatteryCase,
        client: RecordingClient,
        auth: AuthResult | None,
        baseline_cache: dict[BaselineKey, tuple[Baseline, str | None]],
    ) -> _CaseExecution:
        """Send one case's baselines and probe request; classify later."""
        ref = f"{battery.api}.battery.{case.probe.value}"
        record = RawRecord(
            probe=case.probe,
            error_convention=battery.error_convention,
            na_reason=case.na_reason,
            requested_size=case.requested_size,
            documented_max=case.documented_max,
            window=case.window,
            expected_status=case.expected_status,
        )
        merged_baselines: dict[str, Req] = {}
        baselines: dict[str, Baseline] = {}
        failed_baselines: dict[str, str] = {}
        if case.na_reason is None:
            for name, request in case.baselines.items():
                merged = _with_auth(auth, request)
                merged_baselines[name] = merged
                baseline, problem = await self._send_baseline(
                    battery, f"{ref}.baseline.{name}", merged, client, baseline_cache
                )
                baselines[name] = baseline
                if problem is not None:
                    failed_baselines[name] = f"baseline_{name}_{problem}"
            outcome = await client.send(ref, _with_auth(auth, case.request))
            record = _record_from(battery, case, outcome, baselines, failed_baselines)
        else:
            outcome = TransportOutcome()
        return _CaseExecution(
            battery=battery,
            case=case,
            record=record,
            outcome=outcome,
            baselines=baselines,
            merged_baselines=merged_baselines,
            merged_request=_with_auth(auth, case.request),
            failed_baselines=failed_baselines,
        )

    async def _finish_case(
        self,
        execution: _CaseExecution,
        context: ProbeContext,
    ) -> dict[str, Any]:
        """Classify one executed case, observe the client, and build the row."""
        battery = execution.battery
        case = execution.case
        record = execution.record
        classification = classify_raw(record)
        client_outcome, client_obs, client_details = await _observe_client(
            case.client_call, context, record, classification
        )
        matched = (
            None
            if case.expected_client_outcome is None
            else client_outcome == case.expected_client_outcome
        )
        row: dict[str, Any] = {
            "api": battery.api,
            "kind": "battery",
            "probe": case.probe.value,
            "raw_outcome": classification.outcome.value,
            "silent_kind": classification.silent_kind.value
            if classification.silent_kind
            else None,
            "reason": classification.reason,
            "details": {
                **classification.details,
                "status_code": record.status_code,
                **(client_details or {}),
            },
            "client_outcome": client_outcome.value,
            "expected_client_outcome": (
                case.expected_client_outcome.value
                if case.expected_client_outcome
                else None
            ),
            "matched_expectations": matched,
            "na_reason": case.na_reason,
            "notes": case.notes,
        }
        response = execution.outcome.response
        if response is not None and response.json_repaired:
            row["details"]["json_repaired"] = True
        if not battery.license_allows_excerpt:
            # The excerpt license gates raw bodies and excerpts; keep
            # every upstream body fragment behind the same gate.
            for key in _BODY_CONTENT_KEYS:
                row["details"].pop(key, None)
        if client_obs is not None and client_obs.note:
            row["client_note"] = client_obs.note
        return _redact_row(row)

    async def _send_baseline(
        self,
        battery: ApiBattery,
        ref: str,
        request: Req,
        client: RecordingClient,
        cache: dict[BaselineKey, tuple[Baseline, str | None]],
    ) -> tuple[Baseline, str | None]:
        """Send one named baseline, or reuse the identical earlier result.

        Both successful and failed baselines are cached for the run so a
        failing baseline is not re-sent for every case that shares it.
        """
        key = _baseline_key(request)
        if key in cache:
            return cache[key]
        outcome = await client.send(ref, request)
        baseline = Baseline()
        if outcome.response is not None:
            baseline = _extract_baseline(battery, outcome.response)
        result = (baseline, outcome.problem)
        cache[key] = result
        return result


def _baseline_key(request: Req) -> BaselineKey:
    """Cache key of one request after the auth merge."""
    return (
        request.method,
        request.url,
        tuple(sorted(request.params.items())),
        tuple(sorted(request.headers.items())),
        _body_key(request),
    )


def _extract_baseline(battery: ApiBattery, response: Any) -> Baseline:
    """Run the battery's count and id extractors over one response."""
    baseline = Baseline()
    baseline.count = _int_or_marked(_safe(battery.count, response))
    extracted_ids = _safe(battery.ids, response)
    if not _is_marked(extracted_ids):
        baseline.ids = [str(item) for item in extracted_ids or []]
    return baseline


def _repair_missing_baselines(
    battery: ApiBattery,
    executions: list[_CaseExecution],
) -> None:
    """Fill a failed unfiltered baseline from another probe's response.

    A transient transport failure on a baseline request can leave an
    ignored-filter probe without its baseline even though an identical
    request later succeeded as another probe (for example P6). A response
    counts as a substitute only when it succeeded below 4xx and its
    extractors produced a count or ids.
    """
    reuse: dict[BaselineKey, Baseline] = {}
    for execution in executions:
        response = execution.outcome.response
        if (
            response is None
            or execution.outcome.problem is not None
            or response.status_code >= _CLIENT_ERROR_MIN
        ):
            continue
        reuse[_baseline_key(execution.merged_request)] = _extract_baseline(
            battery, response
        )
    for execution in executions:
        for name in list(execution.failed_baselines):
            if name != "unfiltered":
                continue
            merged = execution.merged_baselines.get(name)
            candidate = reuse.get(_baseline_key(merged)) if merged else None
            if candidate is None or (candidate.count is None and not candidate.ids):
                continue
            execution.baselines[name] = candidate
            execution.failed_baselines.pop(name)
            execution.record = _record_from(
                battery,
                execution.case,
                execution.outcome,
                execution.baselines,
                execution.failed_baselines,
            )


def _body_key(request: Req) -> str:
    if request.json is not None:
        return "json:" + json.dumps(request.json, sort_keys=True, separators=(",", ":"))
    if request.data is not None:
        if isinstance(request.data, bytes):
            return "bytes:" + request.data.hex()
        if isinstance(request.data, Mapping):
            return "form:" + json.dumps(
                dict(request.data), sort_keys=True, separators=(",", ":")
            )
        return "data:" + str(request.data)
    return ""


def _with_auth(auth: AuthResult | None, request: Req) -> Req:
    if auth is None:
        return request
    return replace(
        request,
        params={**auth.params, **request.params},
        headers={**auth.headers, **request.headers},
    )


def _record_from(
    battery: ApiBattery,
    case: BatteryCase,
    outcome: TransportOutcome,
    baselines: dict[str, Baseline],
    failed_baselines: dict[str, str],
) -> RawRecord:
    record = RawRecord(
        probe=case.probe,
        error_convention=battery.error_convention,
        transport_problem=outcome.problem,
        na_reason=case.na_reason,
        requested_size=case.requested_size,
        documented_max=case.documented_max,
        window=case.window,
        expected_status=case.expected_status,
        offset=case_offset(case),
        unfiltered_count=_baseline_count(baselines, "unfiltered"),
        filtered_count=_baseline_count(baselines, "filtered"),
        first_page_ids=_baseline_ids(baselines, "first_page"),
        last_in_window_ids=_baseline_ids(baselines, "last_in_window_page"),
        baseline_problems=dict(failed_baselines),
    )
    response = outcome.response
    if response is None:
        return record
    body_error = _safe(battery.native_error, response)
    count = _int_or_marked(_safe(battery.count, response))
    echoed = _int_or_marked(_safe(battery.echoed_page_size, response))
    next_link = _safe(battery.has_next_link, response)
    ids = _safe(battery.ids, response)
    ids_list = [str(item) for item in ids or []] if not _is_marked(ids) else []
    if battery.returned_count is not None:
        returned_count = _int_or_marked(_safe(battery.returned_count, response))
    elif not _is_marked(ids):
        returned_count = len(ids_list)
    else:
        returned_count = None
    return replace(
        record,
        status_code=response.status_code,
        content_type=response.headers.get("content-type"),
        body_head=response.head()[:500] if response.body else None,
        warnings_text=_warnings_text(response),
        body_error=body_error
        if isinstance(body_error, str) and not _is_marked(body_error)
        else None,
        count=count,
        returned_count=returned_count,
        ids=ids_list,
        echoed_page_size=echoed,
        has_next_link=bool(next_link) if not _is_marked(next_link) else False,
        quota_header_names=detect_quota_headers(response.headers),
    )


def _warnings_text(response: Any) -> str | None:
    """Serialize a top-level ``warnings`` element of a 2xx JSON body, if any."""
    try:
        parsed = response.json()
    except (ValueError, AttributeError):
        return None
    if isinstance(parsed, dict) and "warnings" in parsed:
        return json.dumps(parsed["warnings"], ensure_ascii=False, default=str)
    return None


def _baseline_count(baselines: dict[str, Baseline], name: str) -> int | None:
    baseline = baselines.get(name)
    return baseline.count if baseline is not None else None


def _baseline_ids(baselines: dict[str, Baseline], name: str) -> list[str]:
    baseline = baselines.get(name)
    return list(baseline.ids) if baseline is not None else []


async def _observe_client(
    call: Any,
    context: ProbeContext,
    record: RawRecord,
    classification: Classification,
) -> tuple[ClientOutcome, ClientObservation | None, dict[str, str] | None]:
    """Run the client-mode call and map its outcome; details carry errors.

    The bibliofabric client uses its own HTTP connection, so the
    recording client's counter cannot tell a client-side guard from a
    response error; the exception type decides.
    """
    if call is None:
        return ClientOutcome.CLIENT_NA, None, None
    try:
        obs = await call(context)
    except ConfigurationError as error:
        return (
            ClientOutcome.CLIENT_GUARDED,
            None,
            {
                "exception": type(error).__name__,
                "message": redact_text(str(error))[:300],
            },
        )
    except BibliofabricError as error:
        return (
            ClientOutcome.CLIENT_RAISED,
            None,
            {
                "exception": type(error).__name__,
                "message": redact_text(str(error))[:300],
            },
        )
    except Exception as error:
        return (
            ClientOutcome.CLIENT_ERROR_UNTYPED,
            None,
            {
                "exception": type(error).__name__,
                "message": redact_text(str(error))[:300],
            },
        )
    obs_returned_count = (
        obs.returned_count
        if obs.returned_count is not None
        else (len(obs.ids) if obs.ids else None)
    )
    outcome = client_returned(
        record,
        classification,
        obs.count,
        obs_returned_count,
        client_silent=obs.returned_silent,
    )
    details = {"client_note": redact_text(obs.note)[:300]} if obs.note else None
    return outcome, obs, details


#: Row detail keys that carry upstream body fragments. They are dropped
#: from battery rows of APIs whose excerpt license is False, so nothing
#: derived from a body is published past the license gate.
_BODY_CONTENT_KEYS = ("body_error", "warnings", "message")


def _redact_text_fields(value: Any) -> Any:
    """Scrub credentials from every string in a row's free-text payload."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {key: _redact_text_fields(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_redact_text_fields(item) for item in value]
    return value


def _redact_row(row: dict[str, Any]) -> dict[str, Any]:
    """Redact the probe-authored text of one result row before it is written.

    ``details``, ``notes``, and ``client_note`` hold free text from spec
    authors and client exceptions; the structured fields carry no text.
    """
    for field_name in ("details", "notes", "client_note", "reason"):
        if row.get(field_name) is not None:
            row[field_name] = _redact_text_fields(row[field_name])
    return row


async def _run_targeted(probe: TargetedProbe, context: ProbeContext) -> dict[str, Any]:
    observations = []
    problems: list[str] = []
    for index in range(max(1, probe.repeats)):
        try:
            observations.append(await probe.raw(context))
        except Exception as error:
            problems.append(f"raw_attempt_{index}_{type(error).__name__}")
    reproduced: bool | None
    details: dict[str, Any] = {}
    if problems:
        reproduced = None
        details["problems"] = problems
        if observations:
            details["repeats"] = [obs.reproduced for obs in observations]
            for index, obs in enumerate(observations):
                details[f"attempt_{index}"] = obs.details
    elif len(observations) > 1 and len({obs.reproduced for obs in observations}) > 1:
        reproduced = None
        details["repeats"] = [obs.reproduced for obs in observations]
        for index, obs in enumerate(observations):
            details[f"attempt_{index}"] = obs.details
    else:
        reproduced = observations[0].reproduced if observations else None
        for index, obs in enumerate(observations):
            details[f"attempt_{index}"] = obs.details
    retired = any(obs.retired for obs in observations)
    if retired:
        # The control request proved the API itself is gone: neither the
        # defect verdict nor the client expectations apply.
        reproduced = None
    observed_count = _observed_count(observations)
    silent_record = RawRecord(
        probe=Probe.P1,
        error_convention=ErrorConvention.AD_HOC_BODY,
        count=observed_count,
    )
    classification = (
        Classification(RawOutcome.SILENT)
        if reproduced is True
        else Classification(RawOutcome.HONORED)
    )
    client_outcome, client_obs, client_details = await _observe_client(
        probe.client, context, silent_record, classification
    )
    raw_leg = (
        None
        if reproduced is None
        else reproduced == (probe.expected_upstream_defect is not None)
    )
    client_leg = (
        None
        if probe.expected_client_outcome is None or retired
        else client_outcome == probe.expected_client_outcome
    )
    if raw_leg is not None and client_leg is not None:
        matched: bool | None = raw_leg and client_leg
    elif raw_leg is not None:
        matched = raw_leg
    elif client_leg is not None:
        matched = client_leg
    else:
        matched = None
    row: dict[str, Any] = {
        "api": probe.api,
        "kind": "targeted",
        "probe": probe.probe_id,
        "raw_outcome": (
            "retired"
            if retired
            else (
                "inconclusive"
                if reproduced is None
                else ("reproduced" if reproduced else "not_reproduced")
            )
        ),
        "reproduced": reproduced,
        "repeats": max(1, probe.repeats),
        "intermittent": probe.intermittent,
        "silent_kind": None,
        "reason": (
            "api_retired_410"
            if retired
            else (None if reproduced is not None else "targeted_inconclusive")
        ),
        "details": {**details, **(client_details or {})},
        "client_outcome": client_outcome.value,
        "expected_upstream_defect": probe.expected_upstream_defect,
        "expected_client_outcome": (
            probe.expected_client_outcome.value
            if probe.expected_client_outcome
            else None
        ),
        "matched_expectations": matched,
        "item_ids": probe.item_ids,
        "description": probe.description,
    }
    if client_obs is not None and client_obs.note:
        row["client_note"] = client_obs.note
    return _redact_row(row)


def _observed_count(observations: list[Any]) -> int | None:
    """Pull the observed count out of a raw observation's details."""
    for obs in observations:
        count = obs.details.get("count")
        if isinstance(count, int):
            return count
    return None


def build_summary(rows: list[dict[str, Any]], run_id: str) -> dict[str, Any]:
    """Aggregate result rows into the summary payload."""
    probes: dict[str, dict[str, Any]] = {}
    apis: dict[str, dict[str, Any]] = {}
    for row in rows:
        api = row.get("api")
        probe = row.get("probe")
        kind = row.get("kind")
        if not isinstance(api, str) or not isinstance(probe, str):
            continue
        by_kind = apis.setdefault(api, {})
        if isinstance(kind, str):
            by_kind.setdefault(kind, {})[probe] = {
                "raw_outcome": row.get("raw_outcome"),
                "silent_kind": row.get("silent_kind"),
                "client_outcome": row.get("client_outcome"),
                "matched_expectations": row.get("matched_expectations"),
            }
        if kind != "battery":
            continue
        bucket = probes.setdefault(probe, {"applicable": 0, "outcomes": {}})
        outcome = row.get("raw_outcome")
        if outcome in (RawOutcome.NOT_APPLICABLE.value, RawOutcome.SKIPPED.value):
            continue
        bucket["applicable"] += 1
        bucket["outcomes"][outcome] = bucket["outcomes"].get(outcome, 0) + 1
    for bucket in probes.values():
        applicable = bucket["applicable"]
        silent = bucket["outcomes"].get(RawOutcome.SILENT.value, 0)
        inconclusive = bucket["outcomes"].get(RawOutcome.INCONCLUSIVE.value, 0)
        bucket["silent_rate"] = round(silent / applicable, 4) if applicable else None
        bucket["inconclusive_rate"] = (
            round(inconclusive / applicable, 4) if applicable else None
        )
    return {"run_id": run_id, "probes": probes, "apis": apis}
