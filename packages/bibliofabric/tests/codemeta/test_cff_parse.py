"""Parsing CITATION.cff documents into CffRecord models.

The fixtures are real CITATION.cff files from public repositories:

- ``mail_deduplicate.yaml`` from kdeldycke/mail-deduplicate (the repository
  carries the GNU GPL v2.0),
- ``virtualizarr.yaml`` from zarr-developers/VirtualiZarr (Apache-2.0
  license),
- ``kani.yaml`` from zhudotexe/kani (MIT license).
"""

import pytest

from bibliofabric.codemeta import (
    CffEntity,
    CffIdentifier,
    CffPerson,
    parse_cff,
    parse_cff_file,
)
from bibliofabric.exceptions import ValidationError

from .conftest import FIXTURES


def test_mail_deduplicate_fixture_parses():
    record = parse_cff_file(FIXTURES / "mail_deduplicate.yaml")
    assert record.title == "Mail Deduplicate"
    assert record.work_type == "software"
    assert record.cff_version == "1.2.0"
    assert record.version == "9.7.2.dev0"
    author = record.authors[0]
    assert isinstance(author, CffPerson)
    assert author.family_names == "Deldycke"
    assert author.email == "kevin@deldycke.com"
    assert author.orcid == "https://orcid.org/0000-0001-9748-9014"
    assert record.date_released is not None
    assert record.date_released.year == 2026


def test_virtualizarr_fixture_parses():
    record = parse_cff_file(FIXTURES / "virtualizarr.yaml")
    assert record.abstract is not None
    assert record.abstract.startswith("Create virtual Zarr stores")
    assert record.license == ["Apache-2.0"]
    assert record.repository_code == "https://github.com/zarr-developers/VirtualiZarr"
    assert len(record.authors) == 10
    orcids = [author.orcid for author in record.authors]
    assert all(orcid is not None for orcid in orcids)


def test_kani_fixture_parses_with_preferred_citation():
    record = parse_cff_file(FIXTURES / "kani.yaml")
    assert record.cff_version == "1.0.0"
    citation = record.preferred_citation
    assert citation is not None
    assert citation.type == "generic"
    assert citation.title == (
        "Kani: A Lightweight and Highly Hackable Framework for Building "
        "Language Model Applications"
    )
    assert citation.start == 65
    assert citation.end == 77
    assert citation.publisher == "Association for Computational Linguistics"
    assert citation.year == 2023


def test_entity_authors_parse():
    """A CFF author may be an organization keyed by ``name``."""
    record = parse_cff(
        """
cff-version: 1.2.0
message: cite this
title: Entity example
authors:
- name: University Twente
  website: https://utwente.nl
"""
    )
    author = record.authors[0]
    assert isinstance(author, CffEntity)
    assert author.name == "University Twente"


def test_identifiers_parse():
    record = parse_cff(
        """
cff-version: 1.2.0
message: cite this
title: Identifiers
authors:
- given-names: Ada
  family-names: Lovelace
identifiers:
- type: doi
  value: 10.5281/zenodo.541438
  description: Zenodo release
- type: url
  value: https://example.org
"""
    )
    ids = record.identifiers or []
    assert [identifier.type for identifier in ids] == ["doi", "url"]
    assert isinstance(ids[0], CffIdentifier)
    assert ids[0].value == "10.5281/zenodo.541438"


def test_yaml_number_version_becomes_a_string():
    """YAML reads an unquoted ``version: 1.0`` as a number; the model does not."""
    record = parse_cff(
        """
cff-version: 1.2.0
message: cite this
title: Numeric version
authors:
- given-names: Ada
  family-names: Lovelace
version: 1.0
"""
    )
    assert record.version == "1.0"


def test_unknown_key_is_rejected():
    """``journal`` lives on references, not at the top level."""
    with pytest.raises(ValidationError, match="journal"):
        parse_cff(
            """
cff-version: 1.2.0
message: cite this
title: Drifted
journal: Journal of Open Source Software
authors:
- given-names: Ada
  family-names: Lovelace
"""
        )


def test_missing_required_keys_are_rejected():
    with pytest.raises(ValidationError, match="cff_version|cff-version"):
        parse_cff("message: cite this\ntitle: No version\n")
    with pytest.raises(ValidationError, match="authors"):
        parse_cff("cff-version: 1.2.0\nmessage: cite this\ntitle: No authors\n")


def test_bad_cff_version_is_rejected():
    with pytest.raises(ValidationError, match="cff-version"):
        parse_cff(
            """
cff-version: v1.2.0
message: cite this
title: Bad version
authors:
- given-names: Ada
  family-names: Lovelace
"""
        )


def test_malformed_yaml_is_rejected():
    with pytest.raises(ValidationError, match="not valid YAML"):
        parse_cff("cff-version: [unclosed")


def test_non_mapping_document_is_rejected():
    with pytest.raises(ValidationError, match="mapping"):
        parse_cff("- just\n- a\n- list\n")
