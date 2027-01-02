"""Offline unit and registry contract tests for monitor specs; no network access."""

import inspect
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest

from bibliofabric.clinicaltrials import ClinicalTrialsClient
from bibliofabric.clinicaltrials.config import ClinicalTrialsSettings
from bibliofabric.crossref import CrossrefClient
from bibliofabric.crossref.config import CrossrefSettings
from bibliofabric.datacite import DataCiteClient
from bibliofabric.datacite.config import DataCiteSettings
from bibliofabric.dataverse import DataverseClient
from bibliofabric.dataverse.config import DataverseSettings
from bibliofabric.europepmc import EuropePmcClient
from bibliofabric.europepmc.config import EuropePmcSettings
from bibliofabric.openaire import OpenAireClient
from bibliofabric.openaire.config import OpenAireSettings
from bibliofabric.opencitations import OpenCitationsClient
from bibliofabric.opencitations.config import OpenCitationsSettings
from bibliofabric.re3data import Re3dataClient
from bibliofabric.re3data.config import Re3dataSettings
from bibliofabric.ror import RorClient
from bibliofabric.ror.config import RorSettings
from bibliofabric.rxiv import RxivClient
from bibliofabric.rxiv.config import RxivSettings
from bibliofabric_monitor.classify import (
    Classification,
    ClientOutcome,
    RawOutcome,
    RawRecord,
    SilentKind,
    classify_raw,
)
from bibliofabric_monitor.registry import discover
from bibliofabric_monitor.runner import _observe_client, _run_targeted
from bibliofabric_monitor.spec import (
    ClientObservation,
    ErrorConvention,
    Observation,
    Probe,
    ProbeContext,
    TargetedProbe,
)
from bibliofabric_monitor.specs import (
    clinicaltrials as clinicaltrials_spec,
    crossref as crossref_spec,
    datacite as datacite_spec,
    dataverse as dataverse_spec,
    europepmc as europepmc_spec,
    openaire as openaire_spec,
    opencitations as opencitations_spec,
    re3data as re3data_spec,
    ror as ror_spec,
    rxiv as rxiv_spec,
)
from bibliofabric_monitor.transport import RecordingClient

_ALL_CREDENTIALS = {
    "BASE_API_KEY": "test-base",
    "CORE_API_KEY": "test-core",
    "NASADS_API_TOKEN": "test-nasads",
    "OPENPOLICYFINDER_API_KEY": "test-opf",
}

_RETIRED_UPSTREAM_DEFECT_PROBES = (
    "openaire.graph-facet-mismatch",
    "openalex.parent-works-subwork",
    "jct.tj-not-found-200",
    "crossref.licenses-query-zero",
    "europepmc.cursor-repeat",
    "hal.unknown-fq-ignored",
    "hal.filemain-rename",
    "nsfawards.error-envelope",
    "nsfawards.id-list",
    "osfpreprints.invalid-date-ignored",
    "re3data.partial-detail-dates",
    "viaf.unknown-index-zero",
    "viaf.quoted-vs-bare",
    "viaf.autosuggest-prefix",
)


def _find_probe(module: Any, probe_id: str) -> TargetedProbe:
    return next(p for p in module.TARGETED if p.probe_id == probe_id)


def _make_context(
    tmp_path: Path,
    api: str,
    http_client: httpx.AsyncClient,
) -> ProbeContext:
    recording = RecordingClient(
        api=api,
        min_interval=0.0,
        raw_dir=tmp_path,
        sink=lambda row: None,
        user_agent="test",
        http_client=http_client,
    )
    return ProbeContext(client=recording, credentials={}, api=api)


def _mock_http_client(
    handler: Callable[[httpx.Request], httpx.Response],
) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_openaire_graph_facet_mismatch_parses_v4_top_level_facets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params.get("facets") == "type":
            return httpx.Response(
                200,
                json={
                    "header": {"numFound": 100, "pageSize": 1},
                    "facets": {"type": {"publication": 90, "dataset": 5}},
                    "results": [],
                },
            )
        if request.url.params.get("filter") == "type:publication":
            return httpx.Response(
                200,
                json={
                    "header": {"numFound": 95, "pageSize": 1},
                    "results": [],
                },
            )
        return httpx.Response(
            200,
            json={"header": {"numFound": 100, "pageSize": 1}, "results": []},
        )

    monkeypatch.setattr(
        openaire_spec,
        "_client",
        lambda _creds: OpenAireClient(
            OpenAireSettings(_env_file=None),
            http_client=_mock_http_client(handler),
        ),
    )
    probe = _find_probe(openaire_spec, "openaire.graph-facet-mismatch")
    async with _mock_http_client(handler) as raw_http:
        row = await _run_targeted(probe, _make_context(tmp_path, "openaire", raw_http))

    assert row["reproduced"] is True
    assert row["details"]["attempt_0"]["facet_counts"] == {
        "publication": 90,
        "dataset": 5,
    }
    assert row["details"]["attempt_0"]["facet_sum"] == 95
    assert row["client_outcome"] == ClientOutcome.CLIENT_RETURNED_SILENT.value
    # The facet disagreement is real, so the retired-defect expectation
    # flags it instead of matching it.
    assert row["matched_expectations"] is False


async def test_openaire_graph_facet_mismatch_reports_not_reproduced_when_counts_agree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params.get("facets") == "type":
            return httpx.Response(
                200,
                json={
                    "header": {"numFound": 2127559, "pageSize": 1},
                    "facets": {"type": {"publication": 1551810, "dataset": 575749}},
                    "results": [],
                },
            )
        if request.url.params.get("filter") == "type:publication":
            return httpx.Response(
                200,
                json={"header": {"numFound": 1551812, "pageSize": 1}, "results": []},
            )
        return httpx.Response(
            200,
            json={"header": {"numFound": 2127559, "pageSize": 1}, "results": []},
        )

    monkeypatch.setattr(
        openaire_spec,
        "_client",
        lambda _creds: OpenAireClient(
            OpenAireSettings(_env_file=None),
            http_client=_mock_http_client(handler),
        ),
    )
    probe = _find_probe(openaire_spec, "openaire.graph-facet-mismatch")
    async with _mock_http_client(handler) as raw_http:
        row = await _run_targeted(probe, _make_context(tmp_path, "openaire", raw_http))

    assert row["reproduced"] is False
    assert row["client_outcome"] == ClientOutcome.CLIENT_RETURNED_CORRECT.value
    assert row["matched_expectations"] is True


async def test_crossref_funders_location_sends_filter_param_and_matches_silent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen_params: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        params = dict(request.url.params)
        seen_params.append(params)
        assert "location" not in params
        assert params.get("filter") == "location:Netherlands"
        return httpx.Response(
            200,
            json={
                "status": "ok",
                "message-type": "funder-list",
                "message": {"total-results": 0, "items": []},
            },
        )

    monkeypatch.setattr(
        crossref_spec,
        "_client",
        lambda _creds: CrossrefClient(
            CrossrefSettings(_env_file=None, mailto=None, plus_token=None),
            http_client=_mock_http_client(handler),
        ),
    )
    probe = _find_probe(crossref_spec, "crossref.funders-location-filter")
    async with _mock_http_client(handler) as raw_http:
        row = await _run_targeted(probe, _make_context(tmp_path, "crossref", raw_http))

    assert len(seen_params) == 2
    assert row["reproduced"] is True
    assert row["client_outcome"] == ClientOutcome.CLIENT_RETURNED_SILENT.value
    assert row["matched_expectations"] is True


async def test_europepmc_book_xml_distinguishes_real_book_xml_from_error_wrapper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    book_xml = "<book-part-wrapper><book-meta><book-id>NBK32884</book-id></book-meta></book-part-wrapper>"

    def ok_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            text=book_xml,
            headers={"content-type": "application/xml"},
        )

    monkeypatch.setattr(
        europepmc_spec,
        "_client",
        lambda _creds: EuropePmcClient(
            EuropePmcSettings(_env_file=None),
            http_client=_mock_http_client(ok_handler),
        ),
    )
    probe = _find_probe(europepmc_spec, "europepmc.bookxml-200-message")
    async with _mock_http_client(ok_handler) as raw_http:
        ok_row = await _run_targeted(
            probe, _make_context(tmp_path, "europepmc", raw_http)
        )

    assert ok_row["reproduced"] is False
    assert ok_row["details"]["attempt_0"]["has_wrapper"] is False
    assert ok_row["client_outcome"] == ClientOutcome.CLIENT_RETURNED_CORRECT.value
    assert ok_row["matched_expectations"] is True

    wrapper_xml = (
        "<ns4:fullTextXMLBean><fullTextXML>"
        "<message>Book XML not available</message>"
        "<isOpenAccess>N</isOpenAccess>"
        "</fullTextXML></ns4:fullTextXMLBean>"
    )

    def wrapper_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            text=wrapper_xml,
            headers={"content-type": "application/xml"},
        )

    monkeypatch.setattr(
        europepmc_spec,
        "_client",
        lambda _creds: EuropePmcClient(
            EuropePmcSettings(_env_file=None),
            http_client=_mock_http_client(wrapper_handler),
        ),
    )
    async with _mock_http_client(wrapper_handler) as raw_http:
        wrapper_row = await _run_targeted(
            probe, _make_context(tmp_path, "europepmc", raw_http)
        )

    assert wrapper_row["reproduced"] is True
    assert wrapper_row["details"]["attempt_0"]["has_wrapper"] is True
    assert wrapper_row["client_outcome"] == ClientOutcome.CLIENT_RAISED.value


async def test_ror_page_cap_and_error_envelopes_map_to_client_guarded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        page = request.url.params.get("page")
        if page == "500":
            return httpx.Response(
                200,
                json={
                    "number_of_results": 10000,
                    "items": [{"id": f"https://ror.org/0{i:08d}"} for i in range(20)],
                },
            )
        return httpx.Response(
            200,
            json={"errors": ["Page must be <= 500 or query syntax invalid"]},
        )

    def client_handler(request: httpx.Request) -> httpx.Response:
        client_requests.append(request)
        return handler(request)

    monkeypatch.setattr(
        ror_spec,
        "_client",
        lambda _creds: RorClient(
            RorSettings(_env_file=None, client_id=None, mailto=None),
            http_client=_mock_http_client(client_handler),
        ),
    )
    async with _mock_http_client(handler) as raw_http:
        ctx = _make_context(tmp_path, "ror", raw_http)
        page_cap_row = await _run_targeted(
            _find_probe(ror_spec, "ror.page-cap"),
            ctx,
        )
        errors_row = await _run_targeted(
            _find_probe(ror_spec, "ror.errors-envelope"),
            ctx,
        )
        colon_row = await _run_targeted(
            _find_probe(ror_spec, "ror.parser-colon"),
            ctx,
        )

    assert "page_size" not in page_cap_row["details"]["message"]
    assert any(req.url.params.get("filter") == "bogus:1" for req in client_requests)
    assert any("query.advanced" in req.url.params for req in client_requests)
    for row in (page_cap_row, errors_row, colon_row):
        assert row["reproduced"] is True
        assert row["client_outcome"] == ClientOutcome.CLIENT_GUARDED.value
        assert row["matched_expectations"] is True


async def test_dataverse_file_id_nesting_discovers_public_file_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    requested_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_paths.append(request.url.path)
        if request.url.path.endswith("/search"):
            return httpx.Response(
                200,
                json={
                    "status": "OK",
                    "data": {
                        "total_count": 2,
                        "items": [
                            {
                                "name": "blocked.tab",
                                "type": "file",
                                "file_id": 4212965,
                                "restricted": True,
                            },
                            {
                                "name": "public.csv",
                                "type": "file",
                                "file_id": 9876543,
                                "restricted": False,
                            },
                        ],
                    },
                },
            )
        if request.url.path.endswith("/files/9876543"):
            return httpx.Response(
                200,
                json={
                    "status": "OK",
                    "data": {
                        "label": "public.csv",
                        "dataFile": {"id": 9876543, "filename": "public.csv"},
                    },
                },
            )
        return httpx.Response(403, json={"status": "ERROR", "message": "Forbidden"})

    monkeypatch.setattr(
        dataverse_spec,
        "_client",
        lambda _creds: DataverseClient(
            DataverseSettings(_env_file=None, api_key=None),
            http_client=_mock_http_client(handler),
        ),
    )
    probe = _find_probe(dataverse_spec, "dataverse.file-id-nesting")
    async with _mock_http_client(handler) as raw_http:
        row = await _run_targeted(probe, _make_context(tmp_path, "dataverse", raw_http))

    assert not any(path.endswith("/files/4212965") for path in requested_paths)
    assert any(path.endswith("/files/9876543") for path in requested_paths)
    assert row["reproduced"] is True
    assert row["client_outcome"] == ClientOutcome.CLIENT_RETURNED_CORRECT.value
    assert row["matched_expectations"] is True


async def test_openaire_funder_filter_zero_and_opencitations_multi_id_emit_silent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def openaire_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"header": {"numFound": 0, "pageSize": 1}, "results": []},
        )

    monkeypatch.setattr(
        openaire_spec,
        "_client",
        lambda _creds: OpenAireClient(
            OpenAireSettings(_env_file=None),
            http_client=_mock_http_client(openaire_handler),
        ),
    )
    oa_probe = _find_probe(openaire_spec, "openaire.graph-funder-filter-zero")
    async with _mock_http_client(openaire_handler) as raw_http:
        oa_row = await _run_targeted(
            oa_probe, _make_context(tmp_path, "openaire", raw_http)
        )

    assert oa_row["reproduced"] is True
    assert oa_row["details"]["attempt_0"]["count"] == 0
    assert oa_row["client_outcome"] == ClientOutcome.CLIENT_RETURNED_SILENT.value
    assert oa_row["matched_expectations"] is True

    def oc_handler(request: httpx.Request) -> httpx.Response:
        if "__" in request.url.path:
            return httpx.Response(200, json=[])
        return httpx.Response(
            200,
            json=[
                {
                    "oci": "06101-06102",
                    "citing": "doi:10.1000/a",
                    "cited": "doi:10.1000/b",
                    "creation": "2020-01-01",
                    "timespan": "P1Y",
                    "journal_sc": "no",
                    "author_sc": "no",
                }
            ],
        )

    monkeypatch.setattr(
        opencitations_spec,
        "_client",
        lambda _creds: OpenCitationsClient(
            OpenCitationsSettings(_env_file=None, access_token=None),
            http_client=_mock_http_client(oc_handler),
        ),
    )
    oc_probe = _find_probe(opencitations_spec, "opencitations.index-multi-id-empty")
    async with _mock_http_client(oc_handler) as raw_http:
        oc_row = await _run_targeted(
            oc_probe, _make_context(tmp_path, "opencitations", raw_http)
        )

    assert oc_row["reproduced"] is True
    assert oc_row["details"]["attempt_0"]["count"] == 0
    assert oc_row["client_outcome"] == ClientOutcome.CLIENT_RETURNED_SILENT.value
    assert oc_row["matched_expectations"] is True


async def test_rxiv_published_sentinels_and_clinicaltrials_id_filter_align_expectations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def rxiv_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "messages": [{"status": "ok", "count": 1, "total": 1}],
                "collection": [
                    {
                        "doi": "10.1101/2026.01.01.000001",
                        "title": "Sentinel preprint",
                        "authors": "Doe, J.",
                        "date": "2026-01-01",
                        "version": "1",
                        "published": "NA",
                    }
                ],
            },
        )

    monkeypatch.setattr(
        rxiv_spec,
        "_client",
        lambda _creds: RxivClient(
            RxivSettings(_env_file=None),
            http_client=_mock_http_client(rxiv_handler),
        ),
    )
    rxiv_probe = _find_probe(rxiv_spec, "rxiv.published-sentinels")
    async with _mock_http_client(rxiv_handler) as raw_http:
        rxiv_row = await _run_targeted(
            rxiv_probe, _make_context(tmp_path, "rxiv", raw_http)
        )

    assert rxiv_row["reproduced"] is True
    assert rxiv_row["client_outcome"] == ClientOutcome.CLIENT_RETURNED_CORRECT.value
    assert rxiv_row["matched_expectations"] is True

    def ct_handler(request: httpx.Request) -> httpx.Response:
        if (
            "filter.ids" in request.url.params
            and "filter.overallStatus" in request.url.params
        ):
            return httpx.Response(200, json={"totalCount": 0, "studies": []})
        return httpx.Response(
            200,
            json={
                "totalCount": 1,
                "studies": [
                    {
                        "protocolSection": {
                            "identificationModule": {
                                "nctId": clinicaltrials_spec.REAL_NCT_ID
                            }
                        }
                    }
                ],
            },
        )

    monkeypatch.setattr(
        clinicaltrials_spec,
        "_client",
        lambda _creds: ClinicalTrialsClient(
            ClinicalTrialsSettings(_env_file=None),
            http_client=_mock_http_client(ct_handler),
        ),
    )
    ct_probe = _find_probe(clinicaltrials_spec, "clinicaltrials.id-filter-ignored")
    async with _mock_http_client(ct_handler) as raw_http:
        ct_row = await _run_targeted(
            ct_probe, _make_context(tmp_path, "clinicaltrials", raw_http)
        )

    assert ct_row["reproduced"] is True
    assert ct_row["client_outcome"] == ClientOutcome.CLIENT_RETURNED_CORRECT.value
    assert ct_row["matched_expectations"] is True


async def test_retired_upstream_defect_probes_stay_registered_and_match_not_reproduced(
    tmp_path: Path,
) -> None:
    specs = discover(credentials=_ALL_CREDENTIALS)
    by_id = {
        probe.probe_id: probe for spec in specs.values() for probe in spec.targeted
    }

    for probe_id in _RETIRED_UPSTREAM_DEFECT_PROBES:
        assert probe_id in by_id, f"{probe_id} must remain registered in TARGETED"
        assert by_id[probe_id].expected_upstream_defect is None

    async def fake_raw(_ctx: ProbeContext) -> Observation:
        return Observation(reproduced=False, details={"status": 404})

    synthetic = TargetedProbe(
        probe_id="synthetic.retired-defect",
        api="test",
        description="Synthetic retired defect probe",
        expected_upstream_defect=None,
        raw=fake_raw,
        client=None,
        expected_client_outcome=None,
    )
    async with _mock_http_client(lambda _req: httpx.Response(200)) as raw_http:
        row = await _run_targeted(synthetic, _make_context(tmp_path, "test", raw_http))

    assert row["raw_outcome"] == "not_reproduced"
    assert row["matched_expectations"] is True


def test_registry_targeted_probes_satisfy_client_and_silent_contracts() -> None:
    specs = discover(credentials=_ALL_CREDENTIALS)
    missing_clients: list[str] = []
    missing_silent_signals: list[str] = []

    for spec in specs.values():
        for probe in spec.targeted:
            if probe.expected_client_outcome is not None and probe.client is None:
                missing_clients.append(probe.probe_id)
            if probe.expected_client_outcome is ClientOutcome.CLIENT_RETURNED_SILENT:
                raw_source = inspect.getsource(probe.raw)
                client_source = (
                    inspect.getsource(probe.client) if probe.client is not None else ""
                )
                has_returned_silent = "returned_silent" in client_source
                has_raw_count = '"count"' in raw_source or "'count'" in raw_source
                if not (has_returned_silent or has_raw_count):
                    missing_silent_signals.append(probe.probe_id)

    assert missing_clients == []
    assert missing_silent_signals == []


async def test_client_returned_silent_requires_silent_signal_or_raw_count(
    tmp_path: Path,
) -> None:
    async def silent_without_signal(_ctx: ProbeContext) -> ClientObservation:
        return ClientObservation(count=0)

    async def silent_with_flag(_ctx: ProbeContext) -> ClientObservation:
        return ClientObservation(count=0, returned_silent=True)

    async with _mock_http_client(lambda _req: httpx.Response(200)) as raw_http:
        ctx = _make_context(tmp_path, "test", raw_http)
        no_count_record = RawRecord(
            probe=Probe.P1, error_convention=ErrorConvention.AD_HOC_BODY, count=None
        )
        with_count_record = RawRecord(
            probe=Probe.P1, error_convention=ErrorConvention.AD_HOC_BODY, count=0
        )
        silent_class = Classification(RawOutcome.SILENT)

        outcome_missing, _, _ = await _observe_client(
            silent_without_signal, ctx, no_count_record, silent_class
        )
        outcome_flag, _, _ = await _observe_client(
            silent_with_flag, ctx, no_count_record, silent_class
        )
        outcome_count, _, _ = await _observe_client(
            silent_without_signal, ctx, with_count_record, silent_class
        )

    assert outcome_missing is ClientOutcome.CLIENT_RETURNED_CORRECT
    assert outcome_flag is ClientOutcome.CLIENT_RETURNED_SILENT
    assert outcome_count is ClientOutcome.CLIENT_RETURNED_SILENT


def _datacite_events_handler(
    date_key: str,
    seen_params: list[dict[str, str]],
) -> Callable[[httpx.Request], httpx.Response]:
    def handler(request: httpx.Request) -> httpx.Response:
        params = dict(request.url.params)
        seen_params.append(params)
        assert params.get("doi") == datacite_spec.EVENTS_PROBE_DOI
        assert params.get("page[size]") == "5"
        assert params.get("sort") == "created"
        return httpx.Response(
            200,
            json={
                "data": [
                    {
                        "id": "event-1",
                        "type": "events",
                        "attributes": {
                            "subj-id": "https://doi.org/10.5438/0012",
                            "obj-id": "https://doi.org/10.5438/0013",
                            "source-id": "datacite-resolution",
                            "relation-type-id": "total-resolutions-regular",
                            date_key: "2019-06-01T00:00:00.000Z",
                        },
                    }
                ],
                "meta": {"total": 1, "total-pages": 1},
            },
        )

    return handler


async def test_datacite_events_typo_date_sends_doi_filter_and_detects_typo(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen_params: list[dict[str, str]] = []
    handler = _datacite_events_handler("occured-at", seen_params)
    monkeypatch.setattr(
        datacite_spec,
        "_client",
        lambda _creds: DataCiteClient(
            DataCiteSettings(_env_file=None, mailto=None),
            http_client=_mock_http_client(handler),
        ),
    )
    probe = _find_probe(datacite_spec, "datacite.events-typo-date")
    async with _mock_http_client(handler) as raw_http:
        row = await _run_targeted(probe, _make_context(tmp_path, "datacite", raw_http))

    assert len(seen_params) == 2
    assert row["reproduced"] is True
    assert row["client_outcome"] == ClientOutcome.CLIENT_RETURNED_SILENT.value
    assert row["matched_expectations"] is True
    assert "occured-at" in row["details"]["attempt_0"]["attribute_keys_sample"]


async def test_datacite_events_typo_date_sends_doi_filter_and_handles_normalized_key(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen_params: list[dict[str, str]] = []
    handler = _datacite_events_handler("occurred-at", seen_params)
    monkeypatch.setattr(
        datacite_spec,
        "_client",
        lambda _creds: DataCiteClient(
            DataCiteSettings(_env_file=None, mailto=None),
            http_client=_mock_http_client(handler),
        ),
    )
    probe = _find_probe(datacite_spec, "datacite.events-typo-date")
    async with _mock_http_client(handler) as raw_http:
        row = await _run_targeted(probe, _make_context(tmp_path, "datacite", raw_http))

    assert len(seen_params) == 2
    assert row["reproduced"] is False
    assert row["client_outcome"] == ClientOutcome.CLIENT_RETURNED_CORRECT.value
    assert row["matched_expectations"] is False
    assert "occurred-at" in row["details"]["attempt_0"]["attribute_keys_sample"]


async def test_re3data_p2_classifies_an_ignored_filter_as_silent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cases = {case.probe: case for case in re3data_spec.BATTERY.cases}
    p2 = cases[Probe.P2]
    assert p2.client_call is not None
    assert p2.expected_client_outcome is ClientOutcome.CLIENT_RETURNED_SILENT

    p2_record = RawRecord(
        probe=Probe.P2,
        error_convention=re3data_spec.BATTERY.error_convention,
        status_code=200,
        count=3553,
        unfiltered_count=3553,
        filtered_count=15,
    )
    classification = classify_raw(p2_record)
    assert classification.outcome is RawOutcome.SILENT
    assert classification.silent_kind is SilentKind.IGNORED_FILTER

    full_catalog_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<list>"
        "<repository><id>r3d100010299</id><name>Repo A</name></repository>"
        "<repository><id>r3d100014169</id><name>Repo B</name></repository>"
        "</list>"
    )

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params.get("country[]") == "NZL"
        return httpx.Response(
            200,
            text=full_catalog_xml,
            headers={"content-type": "application/xml"},
        )

    monkeypatch.setattr(
        re3data_spec,
        "_client",
        lambda _creds: Re3dataClient(
            Re3dataSettings(_env_file=None),
            http_client=_mock_http_client(handler),
        ),
    )
    small_record = RawRecord(
        probe=Probe.P2,
        error_convention=re3data_spec.BATTERY.error_convention,
        status_code=200,
        count=2,
        unfiltered_count=2,
        filtered_count=1,
    )
    small_class = classify_raw(small_record)
    assert small_class.outcome is RawOutcome.SILENT
    assert small_class.silent_kind is SilentKind.IGNORED_FILTER

    async with _mock_http_client(handler) as raw_http:
        outcome, obs, _ = await _observe_client(
            p2.client_call,
            _make_context(tmp_path, "re3data", raw_http),
            small_record,
            small_class,
        )

    assert outcome is ClientOutcome.CLIENT_RETURNED_SILENT
    assert obs is not None
    assert obs.count == 2


@pytest.mark.parametrize(
    ("plain", "correct", "typo", "reproduced"),
    [
        # The nightly of 2027-01-01, while DataCite reindexed.
        (133_351_139, 13_358_610, 145_473_001, True),
        (145_501_713, 15_144_892, 15_144_892, False),
    ],
)
async def test_datacite_ignored_filter_survives_moving_totals(
    tmp_path: Path, plain: int, correct: int, typo: int, *, reproduced: bool
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        params = request.url.params
        total = (
            correct
            if "client-id" in params
            else typo
            if "clint-id" in params
            else plain
        )
        return httpx.Response(200, json={"data": [], "meta": {"total": total}})

    async with _mock_http_client(handler) as raw_http:
        observation = await datacite_spec._ignored_filter_raw(
            _make_context(tmp_path, "datacite", raw_http)
        )
    assert observation.reproduced is reproduced
