"""Unit tests for inconclusive verdicts when a probe input is unobservable.

A challenge, a non-200 status, or an unreadable body must yield
``reproduced=None``; only a readable answer may yield True or False. No
network access: every probe runs against ``httpx.MockTransport``.
"""

import json
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
import pytest

from bibliofabric_monitor.classify import RawRecord, classify_raw
from bibliofabric_monitor.redact import REDACTED
from bibliofabric_monitor.runner import _observe_client, user_agent
from bibliofabric_monitor.spec import (
    BatteryCase,
    ClientObservation,
    ClientOutcome,
    ErrorConvention,
    Probe,
    ProbeContext,
    Req,
    case_offset,
)
from bibliofabric_monitor.specs.crossref import _doi_or_raw
from bibliofabric_monitor.specs.dblp import _unknown_param_raw
from bibliofabric_monitor.specs.nihreporter import (
    FAMILY_APPL_ID,
    _appl_ids_family_raw,
    _serial_part,
)
from bibliofabric_monitor.specs.pubmed import _unknown_uid_raw
from bibliofabric_monitor.specs.semanticscholar import _citations_window_raw
from bibliofabric_monitor.transport import RecordingClient, load_credentials


def _handler_json(payload: Any, status: int = 200) -> httpx.Response:
    return httpx.Response(status, json=payload)


@asynccontextmanager
async def probe_context(
    tmp_path: Path, handler: Any
) -> AsyncGenerator[ProbeContext, None]:
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = RecordingClient(
            api="test",
            min_interval=0.0,
            raw_dir=tmp_path / "raw",
            sink=lambda row: None,
            user_agent="test",
            http_client=http_client,
        )
        yield ProbeContext(client=client, credentials={}, api="test")


# --------------------------------------------------------------------------
# Item 1: unobservable inputs give None, readable answers keep the verdict.
# --------------------------------------------------------------------------


async def test_dblp_unknown_param_unreadable_answer_is_inconclusive(
    tmp_path: Path,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "zzzz" not in str(request.url.params):
            # 200 but the body carries no hits.@total: the count was not
            # observed.
            return _handler_json({"result": {"hits": {}}})
        return _handler_json({"result": {"hits": {"@total": "5"}}})

    async with probe_context(tmp_path, handler) as ctx:
        obs = await _unknown_param_raw(ctx)
    assert obs.reproduced is None
    assert obs.details["problem"] == "unreadable_count_plain"


async def test_dblp_unknown_param_rate_limited_is_inconclusive(
    tmp_path: Path,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "zzzz" in str(request.url.params):
            return httpx.Response(429, headers={"Retry-After": "120"})
        return _handler_json({"result": {"hits": {"@total": "5"}}})

    async with probe_context(tmp_path, handler) as ctx:
        obs = await _unknown_param_raw(ctx)
    assert obs.reproduced is None
    assert obs.details["problem"] == "http_429_extra"


async def test_dblp_unknown_param_readably_filtered_is_false(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        # The bogus parameter changes the answer: the defect is absent.
        total = "5" if "zzzz" not in str(request.url.params) else "3"
        return _handler_json({"result": {"hits": {"@total": total}}})

    async with probe_context(tmp_path, handler) as ctx:
        obs = await _unknown_param_raw(ctx)
    assert obs.reproduced is False


async def test_dblp_unknown_param_loud_rejection_is_false(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "zzzz" in str(request.url.params):
            return _handler_json({"error": "bogus parameter"}, status=400)
        return _handler_json({"result": {"hits": {"@total": "5"}}})

    async with probe_context(tmp_path, handler) as ctx:
        obs = await _unknown_param_raw(ctx)
    assert obs.reproduced is False


async def test_crossref_doi_or_unreadable_count_is_inconclusive(
    tmp_path: Path,
) -> None:
    async with probe_context(
        tmp_path, lambda request: _handler_json({"message": {}})
    ) as ctx:
        obs = await _doi_or_raw(ctx)
    assert obs.reproduced is None
    assert obs.details["problem"] == "unreadable_count"


async def test_crossref_doi_or_nonzero_count_is_false(tmp_path: Path) -> None:
    async with probe_context(
        tmp_path, lambda request: _handler_json({"message": {"total-results": 7}})
    ) as ctx:
        obs = await _doi_or_raw(ctx)
    assert obs.reproduced is False


async def test_pubmed_unknown_uid_honors_status_classes(tmp_path: Path) -> None:
    cases: list[tuple[Any, bool | None]] = [
        (_handler_json({"result": {"uids": []}}), False),  # clean answer
        (httpx.Response(200, text="<ERROR>uid not found</ERROR>"), True),
        (httpx.Response(200, text="<html>verify you are human</html>"), None),
        (httpx.Response(429, headers={"Retry-After": "120"}), None),
        (_handler_json({"error": "no such uid"}, status=404), False),
    ]
    for response, expected in cases:

        def handler(
            request: httpx.Request, response: httpx.Response = response
        ) -> httpx.Response:
            return response

        async with probe_context(tmp_path, handler) as ctx:
            obs = await _unknown_uid_raw(ctx)
        assert obs.reproduced is expected, response


# --------------------------------------------------------------------------
# Item 2: the citations-window verdict rests on the observed boundary.
# --------------------------------------------------------------------------


def _s2_handler(boundary: Any) -> Any:
    """Build a Semantic Scholar mock: citationCount 24000, full pages up to
    offset 9000, and ``boundary`` answering the request at offset 10000."""

    def handler(request: httpx.Request) -> httpx.Response:
        if "/citations" not in str(request.url):
            return _handler_json({"citationCount": 24000})
        offset = int(request.url.params.get("offset", "0"))
        if offset >= 10000:
            return boundary(offset)
        return _handler_json(
            {"data": [{"citingPaper": {}}] * 1000, "next": offset + 1000}
        )

    return handler


async def test_citations_window_empty_boundary_page_reproduces(tmp_path: Path) -> None:
    async with probe_context(
        tmp_path, _s2_handler(lambda offset: _handler_json({"data": []}))
    ) as ctx:
        obs = await _citations_window_raw(ctx)
    assert obs.reproduced is True
    assert obs.details["reachable_edges"] == 10000
    assert obs.details["crossed_boundary"] is True


async def test_citations_window_serving_past_boundary_is_false(tmp_path: Path) -> None:
    async with probe_context(
        tmp_path,
        _s2_handler(
            lambda offset: _handler_json({"data": [{"citingPaper": {}}] * 1000})
        ),
    ) as ctx:
        obs = await _citations_window_raw(ctx)
    assert obs.reproduced is False


async def test_citations_window_boundary_rejection_is_false(tmp_path: Path) -> None:
    async with probe_context(
        tmp_path,
        _s2_handler(lambda offset: _handler_json({"error": "bad"}, status=400)),
    ) as ctx:
        obs = await _citations_window_raw(ctx)
    assert obs.reproduced is False


async def test_citations_window_rate_limited_is_inconclusive(tmp_path: Path) -> None:
    async with probe_context(
        tmp_path,
        _s2_handler(lambda offset: httpx.Response(429, headers={"Retry-After": "120"})),
    ) as ctx:
        obs = await _citations_window_raw(ctx)
    assert obs.reproduced is None


async def test_citations_window_unreadable_count_is_inconclusive(
    tmp_path: Path,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "/citations" in str(request.url):
            return _handler_json({"data": []})
        return _handler_json({"citationCount": "many"})

    async with probe_context(tmp_path, handler) as ctx:
        obs = await _citations_window_raw(ctx)
    assert obs.reproduced is None
    assert obs.details["problem"] == "unreadable_citation_count"


async def test_citations_window_small_paper_is_inconclusive(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "/citations" in str(request.url):
            return _handler_json({"data": []})
        return _handler_json({"citationCount": 5000})

    async with probe_context(tmp_path, handler) as ctx:
        obs = await _citations_window_raw(ctx)
    assert obs.reproduced is None
    assert obs.details["problem"] == "paper_below_window"


# --------------------------------------------------------------------------
# Item 3: one appl id on both legs, renumbered intramural projects count once.
# --------------------------------------------------------------------------


def test_serial_part_strips_activity_code() -> None:
    assert _serial_part("Z01DE000712") == "DE000712"
    assert _serial_part("ZIADE000712") == "DE000712"
    assert _serial_part("ZIKDE000712") == "DE000712"
    assert _serial_part("R01GM123456") == "GM123456"
    assert _serial_part("weird") == "weird"


def _nih_handler(core_projects: list[str]) -> Any:
    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content.decode("utf-8"))
        assert payload["criteria"] == {"appl_ids": [FAMILY_APPL_ID]}
        return _handler_json(
            {
                "meta": {"total": len(core_projects)},
                "results": [{"coreproject": core} for core in core_projects],
            }
        )

    return handler


async def test_nih_family_renumbered_project_is_not_reproduced(tmp_path: Path) -> None:
    cores = ["Z01DE000712", "ZIADE000712", "ZIKDE000712"]
    async with probe_context(tmp_path, _nih_handler(cores)) as ctx:
        obs = await _appl_ids_family_raw(ctx)
    assert obs.reproduced is False
    assert obs.details["distinct_core_project_nums"] == 3
    assert obs.details["distinct_serial_parts"] == 1


async def test_nih_family_distinct_projects_reproduce(tmp_path: Path) -> None:
    cores = ["Z01DE000712", "R01GM123456"]
    async with probe_context(tmp_path, _nih_handler(cores)) as ctx:
        obs = await _appl_ids_family_raw(ctx)
    assert obs.reproduced is True
    assert obs.details["distinct_serial_parts"] == 2


async def test_nih_family_without_records_is_inconclusive(tmp_path: Path) -> None:
    async with probe_context(tmp_path, _nih_handler([])) as ctx:
        obs = await _appl_ids_family_raw(ctx)
    assert obs.reproduced is None
    assert obs.details["problem"] == "no_records"


# --------------------------------------------------------------------------
# Item 4 and 6: User-Agent contact and case_offset ambiguity.
# --------------------------------------------------------------------------


def test_user_agent_without_mailto_carries_project_url_only() -> None:
    agent = user_agent(None)
    assert "mailto" not in agent
    assert "github.com/utsmok/bibliofabric" in agent


def test_user_agent_with_mailto_adds_contact() -> None:
    agent = user_agent("person@example.org")
    assert "mailto person@example.org" in agent


def test_load_credentials_reads_monitor_mailto(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("MONITOR_MAILTO", raising=False)
    env = tmp_path / ".env"
    env.write_text(
        "MONITOR_MAILTO=person@example.org\nOTHER=secret\n", encoding="utf-8"
    )
    credentials = load_credentials(env)
    assert credentials["MONITOR_MAILTO"] == "person@example.org"


def test_case_offset_ignores_date_valued_candidates() -> None:
    date_case = BatteryCase(
        probe=Probe.P4,
        request=Req(url="https://example.org", params={"from": "2020-01-01"}),
    )
    assert case_offset(date_case) is None
    mixed_case = BatteryCase(
        probe=Probe.P4,
        request=Req(
            url="https://example.org", params={"from": "2020-01-01", "offset": "40"}
        ),
    )
    assert case_offset(mixed_case) == 40
    filter_case = BatteryCase(
        probe=Probe.P4,
        request=Req(
            url="https://example.org", params={"f": "pro.t", "s": "10", "p": "1"}
        ),
    )
    assert case_offset(filter_case) == 0


# --------------------------------------------------------------------------
# redact_text call sites in runner.py.
# --------------------------------------------------------------------------


def _classification() -> Any:
    record = RawRecord(probe=Probe.P6, error_convention=ErrorConvention.HTTP_STATUS)
    return record, classify_raw(record)


async def test_observe_client_redacts_error_message(tmp_path: Path) -> None:
    async def call(context: ProbeContext) -> ClientObservation:
        raise ValueError("request failed: https://api.test/x?api_key=SECRETVALUE")

    record, classification = _classification()
    async with probe_context(tmp_path, lambda request: httpx.Response(200)) as ctx:
        outcome, _obs, details = await _observe_client(
            call, ctx, record, classification
        )
    assert outcome is ClientOutcome.CLIENT_ERROR_UNTYPED
    assert details is not None
    assert "SECRETVALUE" not in details["message"]
    assert REDACTED in details["message"]


async def test_observe_client_redacts_note(tmp_path: Path) -> None:
    async def call(context: ProbeContext) -> ClientObservation:
        return ClientObservation(
            count=1, note="answered https://api.test/x?api_key=SECRETVALUE"
        )

    record, classification = _classification()
    async with probe_context(tmp_path, lambda request: httpx.Response(200)) as ctx:
        outcome, _obs, details = await _observe_client(
            call, ctx, record, classification
        )
    assert details is not None
    assert "SECRETVALUE" not in details["client_note"]
    assert REDACTED in details["client_note"]
