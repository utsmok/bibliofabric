"""Parsing: typed models against trimmed real payloads and coercion rules."""

from bibliofabric.clinicaltrials import Study
from bibliofabric.clinicaltrials.models import (
    DateStruct,
    GzipStats,
    OutcomeMeasure,
    PartialDateStruct,
)

from ..conftest import load_fixture, study


def test_single_study_parses_with_typed_dates():
    raw = load_fixture("study.json")
    record = Study.model_validate(raw)
    assert record.has_results is True
    protocol = record.protocol_section
    assert protocol is not None
    status = protocol.status_module
    assert status is not None
    # Study dates the registry knows fully carry a DateStruct; participant
    # facing dates (start, completion) carry a PartialDateStruct because
    # month-only values are legal upstream.
    assert isinstance(status.start_date_struct, PartialDateStruct)
    assert status.start_date_struct.type is not None
    assert isinstance(status.last_update_post_date_struct, DateStruct)


def test_extra_fields_are_kept():
    raw = study("NCT00841061")
    raw["protocolSection"]["identificationModule"]["futureField"] = "x"
    record = Study.model_validate(raw)
    protocol = record.protocol_section
    assert protocol is not None
    identification = protocol.identification_module
    assert identification is not None
    extras = identification.model_extra
    assert extras is not None
    assert extras["futureField"] == "x"


def test_scalar_condition_is_wrapped_into_a_list():
    raw = study("NCT00841061")
    raw["protocolSection"]["conditionsModule"]["conditions"] = "Anemia"
    record = Study.model_validate(raw)
    protocol = record.protocol_section
    assert protocol is not None
    conditions = protocol.conditions_module
    assert conditions is not None
    assert conditions.conditions == ["Anemia"]


def test_alias_and_snake_case_both_construct():
    raw = load_fixture("study.json")
    identification = raw["protocolSection"]["identificationModule"]
    by_wire = Study.model_validate(
        {"protocolSection": {"identificationModule": identification}}
    )
    by_name = Study.model_validate(
        {"protocol_section": {"identification_module": identification}}
    )
    protocol_a = by_wire.protocol_section
    protocol_b = by_name.protocol_section
    assert protocol_a is not None and protocol_b is not None
    assert protocol_a.identification_module is not None
    assert protocol_b.identification_module is not None
    assert protocol_a.identification_module.nct_id == (
        protocol_b.identification_module.nct_id
    )


def test_outcome_measure_deep_fields_round_trip():
    raw = load_fixture("study.json")
    outcome_raw = raw["resultsSection"]["outcomeMeasuresModule"]["outcomeMeasures"][0]
    record = Study.model_validate(raw)
    results = record.results_section
    assert results is not None
    module = results.outcome_measures_module
    assert module is not None
    outcome = module.outcome_measures[0]
    assert isinstance(outcome, OutcomeMeasure)
    assert outcome.title == outcome_raw["title"]
    assert outcome.param_type == outcome_raw["paramType"]


def test_stats_models_parse():
    sizes = GzipStats.model_validate(load_fixture("stats_size.json"))
    assert sizes.average_size_bytes is not None
    assert sizes.average_size_bytes > 0
    first = sizes.largest_studies[0]
    assert first.id is not None
    assert first.id.startswith("NCT")
