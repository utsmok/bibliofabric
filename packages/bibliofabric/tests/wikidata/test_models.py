"""Model and helper regressions against the wire shapes of the fixtures."""

import pytest
from pydantic import ValidationError as PydanticValidationError

from bibliofabric.wikidata._async.base import join_values
from bibliofabric.wikidata.models import (
    Claim,
    Reference,
    RestProperty,
    RestSearchResult,
    SparqlBindingValue,
    SparqlResult,
)

from .conftest import load_fixture


def test_snaks_order_reads_the_dashed_wire_name():
    record = {
        "hash": "a" * 40,
        "snaks": {
            "P248": [
                {
                    "snaktype": "value",
                    "property": "P248",
                    "datavalue": {"value": "Q5", "type": "wikibase-entityid"},
                }
            ]
        },
        "snaks-order": ["P248"],
    }
    reference = Reference.model_validate(record)
    assert reference.snaks_order == ["P248"]


def test_qualifiers_order_reads_the_dashed_wire_name():
    record = {
        "mainsnak": {
            "snaktype": "value",
            "property": "P569",
            "datavalue": {"value": "1952-03-11", "type": "time"},
        },
        "type": "statement",
        "rank": "normal",
        "qualifiers": {},
        "qualifiers-order": ["P1319"],
    }
    claim = Claim.model_validate(record)
    assert claim.qualifiers_order == ["P1319"]


def test_rest_property_reads_the_data_type_alias():
    prop = RestProperty.model_validate({"id": "P31", "data_type": "wikibase-item"})
    assert prop.datatype == "wikibase-item"


def test_rest_search_result_allows_null_display_label():
    hit = RestSearchResult.model_validate({"id": "Q42", "display-label": None})
    assert hit.display_label is None


def test_sparql_binding_value_reads_xml_lang():
    term = SparqlBindingValue.model_validate(
        {"type": "literal", "value": "first", "xml:lang": "en"}
    )
    assert term.xml_lang == "en"


def test_sparql_select_answer_validates():
    result = SparqlResult.model_validate(load_fixture("sparql_result.json"))
    assert result.boolean is None
    assert result.rows()


def test_sparql_ask_answer_validates():
    result = SparqlResult.model_validate({"head": {}, "boolean": True})
    assert result.boolean is True
    assert result.results is None
    assert result.rows() == []


def test_sparql_answer_needs_exactly_one_of_results_or_boolean():
    with pytest.raises(PydanticValidationError):
        SparqlResult.model_validate({"head": {}})
    with pytest.raises(PydanticValidationError):
        SparqlResult.model_validate({"head": {}, "boolean": True, "results": {}})


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        ("en|nl", "en|nl"),
        (50, "50"),
        (True, "yes"),
        (False, "no"),
        (0.5, "0.5"),
        (["Q42", "P31"], "Q42|P31"),
    ],
)
def test_join_values_converts_scalars(value: object, expected: object):
    assert join_values(value) == expected
