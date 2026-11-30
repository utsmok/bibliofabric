"""Parsing codemeta.json documents into CodemetaRecord models.

The fixtures are real codemeta.json files from public repositories:

- ``pymap3d.json`` from geospace-code/pymap3d (BSD 2-Clause license),
- ``pubchempy.json`` from mcs07/PubChemPy (MIT license),
- ``codemeta_vocabulary.json`` from codemeta/codemeta (Apache-2.0 license).
"""

import json

import pytest

from bibliofabric.codemeta import (
    CodemetaAgent,
    CodemetaRecord,
    parse_codemeta,
    parse_codemeta_file,
)
from bibliofabric.exceptions import ValidationError

from .conftest import FIXTURES, as_agent, load_codemeta


def test_pymap3d_fixture_parses():
    record = parse_codemeta_file(FIXTURES / "pymap3d.json")
    assert record.entity_type == "SoftwareSourceCode"
    assert record.name == "PyMap3d"
    assert record.license == ["https://spdx.org/licenses/BSD-2-Clause"]
    assert record.keywords == ["coordinate transformation"]
    assert record.programming_language == ["Python"]
    funder = as_agent(record.funder[0] if record.funder else None)
    assert funder.name == "AFOSR"
    assert funder.entity_type == "Organization"


def test_pubchempy_fixture_parses_with_jsonld_alias_keys():
    """The file spells JSON-LD keywords ``type`` and ``id`` without the @."""
    record = parse_codemeta_file(FIXTURES / "pubchempy.json")
    assert record.entity_type == "SoftwareSourceCode"
    assert record.name == "PubChemPy"
    author = as_agent(record.author[0] if record.author else None)
    assert author.entity_type == "Person"
    assert author.given_name == "Matthew"
    assert author.family_name == "Swain"
    assert author.id == "https://orcid.org/0000-0001-6428-5189"
    assert record.date_created is not None and record.date_created.year == 2013
    assert record.software_version == "1.0.5"
    assert record.related_link == [
        "https://pypi.org/project/PubChemPy/",
        "https://docs.pubchempy.org",
    ]


def test_codemeta_vocabulary_fixture_parses():
    record = parse_codemeta_file(FIXTURES / "codemeta_vocabulary.json")
    assert record.name is not None and record.name.startswith("CodeMeta:")
    assert record.version == "4.0"
    author = as_agent(record.author[0] if record.author else None)
    assert author.family_name == "Boettiger"
    assert author.id == "http://orcid.org/0000-0002-1642-628X"
    assert record.contributor is not None and len(record.contributor) > 10
    assert record.issue_tracker == ["https://github.com/codemeta/codemeta/issues"]
    assert record.license == ["https://spdx.org/licenses/Apache-2.0"]


def test_parse_codemeta_accepts_a_mapping():
    data = json.loads(load_codemeta("pymap3d.json"))
    assert parse_codemeta(data).name == "PyMap3d"


def test_single_object_agent_fields_wrap_into_a_list():
    data = json.loads(load_codemeta("pymap3d.json"))
    assert isinstance(data["funder"], dict)
    record = parse_codemeta(data)
    funder = as_agent(record.funder[0] if record.funder else None)
    assert funder.name == "AFOSR"


def test_legacy_2_0_term_spelling_parses():
    """``contIntegration`` is the CodeMeta 2.0 spelling of the CI term."""
    record = parse_codemeta(
        {
            "@context": "https://doi.org/10.5063/schema/codemeta-2.0",
            "@type": "SoftwareSourceCode",
            "name": "Legacy",
            "contIntegration": "https://ci.example.org/legacy",
        }
    )
    assert record.continuous_integration == ["https://ci.example.org/legacy"]


def test_unknown_term_is_rejected():
    """``audience`` is schema.org but not in the CodeMeta vocabulary."""
    with pytest.raises(ValidationError, match="audience"):
        parse_codemeta(
            {
                "@context": "https://w3id.org/codemeta/3.0",
                "@type": "SoftwareSourceCode",
                "name": "Drifted",
                "audience": "researchers",
            }
        )


def test_missing_context_is_rejected():
    with pytest.raises(ValidationError, match="@context"):
        parse_codemeta({"@type": "SoftwareSourceCode", "name": "NoContext"})


def test_non_codemeta_context_is_rejected():
    with pytest.raises(ValidationError, match="@context"):
        parse_codemeta(
            {"@context": "https://schema.org", "@type": "SoftwareSourceCode"}
        )


def test_unknown_record_type_is_rejected():
    with pytest.raises(ValidationError, match="@type"):
        parse_codemeta(
            {"@context": "https://w3id.org/codemeta/3.0", "@type": "Dataset"}
        )


def test_graph_form_is_rejected():
    document = {"@context": "https://w3id.org/codemeta/3.0", "@graph": []}
    with pytest.raises(ValidationError, match="@graph"):
        parse_codemeta(document)


def test_malformed_json_is_rejected():
    with pytest.raises(ValidationError, match="not valid JSON"):
        parse_codemeta("{not json")


def test_non_object_document_is_rejected():
    with pytest.raises(ValidationError, match="JSON object"):
        parse_codemeta(json.dumps(["SoftwareSourceCode"]))


def test_partial_dates_are_rejected():
    """schema.org allows year-only dates; the model requires full ISO dates."""
    with pytest.raises(ValidationError):
        parse_codemeta(
            {
                "@context": "https://w3id.org/codemeta/3.0",
                "@type": "SoftwareSourceCode",
                "name": "Partial",
                "dateCreated": "2013",
            }
        )


def test_record_reads_back_as_a_codemeta_record():
    record = parse_codemeta(load_codemeta("pymap3d.json"))
    assert isinstance(record, CodemetaRecord)
    assert isinstance(record.author[0] if record.author else None, CodemetaAgent)
