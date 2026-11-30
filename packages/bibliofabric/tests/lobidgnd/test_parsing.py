"""Offline model checks: coercions and the raw fixtures (run once)."""

import json
from pathlib import Path

import pytest

from bibliofabric.lobidgnd import (
    GndResource,
    GndSuggestion,
    IdLabel,
    ReconcileManifest,
    ReconcileResponse,
    SameAsEntry,
    iter_gnd_jsonl,
)

FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIXTURES / name).read_text())


def test_plain_string_becomes_a_label():
    node = IdLabel.model_validate("Leipzig")
    assert node.id is None
    assert node.label == "Leipzig"


def test_plain_uri_becomes_a_same_as_entry():
    entry = SameAsEntry.model_validate("https://viaf.org/viaf/24605064")
    assert entry.id == "https://viaf.org/viaf/24605064"


def test_place_fixture_parses():
    place = GndResource.model_validate(load("resource_place.json"))
    assert place.gnd_identifier == "4074335-4"
    assert place.has_geometry[0].as_wkt == ["Point ( -000.125740 +051.508530 )"]
    assert place.exact_match[0].id == "http://zbw.eu/stw/descriptor/30103-0"


def test_unknown_fields_stay_reachable():
    record = GndResource.model_validate(load("resource_person.json"))
    extra = record.model_extra or {}
    assert "hasChild" in extra
    assert record.date_of_birth == ["1749-08-28"]


def test_suggestions_parse():
    suggestions = [GndSuggestion.model_validate(item) for item in load("suggest.json")]
    assert suggestions[3].image is not None
    assert suggestions[0].label is not None
    assert suggestions[0].label.startswith("Twain")


def test_reconcile_manifest_and_answer_parse():
    manifest = ReconcileManifest.model_validate(load("reconcile_manifest.json"))
    assert manifest.default_types[4].id == "Work"
    answer = ReconcileResponse.model_validate(load("reconcile_answer.json"))
    candidates = answer.candidates("q0")
    assert candidates[0].score == pytest.approx(49.02694)


def test_jsonl_reader_yields_records():
    records = list(iter_gnd_jsonl(FIXTURES / "countries.jsonl"))
    assert records[0].preferred_name == "Ägypten (Altertum)"
