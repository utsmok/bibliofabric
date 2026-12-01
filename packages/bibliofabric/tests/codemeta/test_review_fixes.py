"""Regression tests for codemeta review fixes."""

import pytest

from bibliofabric import ValidationError
from bibliofabric.codemeta import (
    CffEntity,
    CffReference,
    parse_cff,
    parse_cff_file,
    parse_codemeta,
    parse_codemeta_file,
)


def test_decode_utf8_errors_raise_validation_error(tmp_path) -> None:
    bad_bytes = b"\xff\xfe"
    with pytest.raises(ValidationError):
        parse_cff(bad_bytes)
    bad_file = tmp_path / "bad.cff"
    bad_file.write_bytes(bad_bytes)
    with pytest.raises(ValidationError):
        parse_cff_file(bad_file)
    with pytest.raises(ValidationError):
        parse_codemeta_file(bad_file)


def test_dependency_items_preserves_single_software_application_dict() -> None:
    record = parse_codemeta(
        {
            "@context": "https://w3id.org/codemeta/3.0",
            "@type": "SoftwareSourceCode",
            "name": "demo",
            "softwareRequirements": {
                "@type": "SoftwareApplication",
                "name": "pydantic",
            },
        }
    )
    assert record.software_requirements is not None
    assert len(record.software_requirements) == 1


def test_cff_entity_orcid_and_reference_bool_month() -> None:
    with pytest.raises(ValueError):
        CffEntity(name="Org", orcid="not-an-orcid")
    with pytest.raises(ValueError):
        CffReference(
            type="article",
            title="Test",
            authors=[{"name": "Org"}],
            month=True,
        )
