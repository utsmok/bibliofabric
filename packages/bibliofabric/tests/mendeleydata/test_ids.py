"""The DOI and id normalizers against the spellings seen in the wild."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.mendeleydata import (
    MendeleyDataDoi,
    normalize_dataset_id,
    normalize_mendeley_data_doi,
)


@pytest.mark.parametrize(
    "value",
    [
        "10.17632/2ysyhzww6t",
        "doi:10.17632/2ysyhzww6t",
        "https://doi.org/10.17632/2ysyhzww6t",
        "http://dx.doi.org/10.17632/2YSYHZWW6T",
        "https://data.mendeley.com/datasets/2ysyhzww6t",
    ],
)
def test_unversioned_doi_forms_read_the_id_without_a_version(value):
    assert normalize_mendeley_data_doi(value) == MendeleyDataDoi("2ysyhzww6t", None)


@pytest.mark.parametrize(
    "value",
    [
        "10.17632/2ysyhzww6t.2",
        "doi:10.17632/2ysyhzww6t.1",
        "https://doi.org/10.17632/2ysyhzww6t.12",
        "https://data.mendeley.com/datasets/2ysyhzww6t/2",
    ],
)
def test_versioned_doi_forms_read_the_id_and_the_version(value):
    parsed = normalize_mendeley_data_doi(value)
    assert parsed.dataset_id == "2ysyhzww6t"
    assert parsed.version in (1, 2, 12)


def test_versioned_doi_and_its_spellings():
    parsed = normalize_mendeley_data_doi("10.17632/2ysyhzww6t.2")
    assert parsed == ("2ysyhzww6t", 2)
    assert parsed.doi == "10.17632/2ysyhzww6t"
    assert parsed.versioned_doi == "10.17632/2ysyhzww6t.2"
    plain = normalize_mendeley_data_doi("10.17632/2ysyhzww6t")
    assert plain.versioned_doi is None and plain.doi == "10.17632/2ysyhzww6t"


@pytest.mark.parametrize(
    "value",
    [
        "10.5061/dryad.7rh4625",
        "10.17632/",
        "10.17632/2ysyhzww6t.0",
        "10.17632/2ysyhzww6t.abc",
        "10.17632/2ysyhzww6t.2/extra",
        "doi:10.17632/not-an-id!",
        "https://example.com/datasets/2ysyhzww6t",
        "",
    ],
)
def test_foreign_values_raise(value):
    with pytest.raises(ConfigurationError):
        normalize_mendeley_data_doi(value)


def test_normalize_dataset_id_accepts_the_bare_id_and_the_dataset_page():
    assert normalize_dataset_id("2ysyhzww6t") == "2ysyhzww6t"
    assert normalize_dataset_id(" 2YSYHZWW6T ") == "2ysyhzww6t"
    assert (
        normalize_dataset_id("https://data.mendeley.com/datasets/2ysyhzww6t")
        == "2ysyhzww6t"
    )


@pytest.mark.parametrize(
    "value",
    [
        "10.17632/2ysyhzww6t",
        "10.17632/2ysyhzww6t.2",
        "https://data.mendeley.com/datasets/2ysyhzww6t/2",
        "https://data.mendeley.com/datasets/",
        "has space",
        "",
    ],
)
def test_normalize_dataset_id_rejects_more_than_an_id(value):
    with pytest.raises(ConfigurationError):
        normalize_dataset_id(value)


def test_version_and_doi_forms_are_case_insensitive():
    assert normalize_mendeley_data_doi("10.17632/2YSYHZWW6T.2") == MendeleyDataDoi(
        "2ysyhzww6t", 2
    )
