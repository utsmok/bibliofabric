"""The identifier helpers: landing URLs, dataSetIds, version spellings."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.sciencedatabank import (
    is_sciencedatabank_doi,
    listing_version,
    parse_dataset_reference,
)

from ..conftest import DATASET


def test_parse_reads_the_id_and_version_of_a_landing_url():
    url = f"https://www.scidb.cn/detail?dataSetId={DATASET}&version=V2"
    assert parse_dataset_reference(url) == (DATASET, "V2")


def test_parse_reads_a_landing_url_without_a_version():
    url = f"https://www.scidb.cn/detail?dataSetId={DATASET}"
    assert parse_dataset_reference(url) == (DATASET, None)


@pytest.mark.parametrize(
    "value",
    [DATASET, "OA_6d0019d3aaeb422ea89c9ed28361e628", "590917046896689152"],
)
def test_parse_accepts_the_id_spellings_the_repository_uses(value):
    assert parse_dataset_reference(value) == (value, None)


@pytest.mark.parametrize(
    "doi",
    [
        "10.57760/sciencedb.018bv",
        "https://doi.org/10.11922/sciencedb.018bv",
    ],
)
def test_parse_refuses_a_doi_because_it_carries_no_id(doi):
    with pytest.raises(ConfigurationError, match="carries no dataSetId"):
        parse_dataset_reference(doi)


@pytest.mark.parametrize("value", ["https://www.scidb.cn/", "10.1371/x", "", "a b"])
def test_parse_refuses_a_value_that_names_no_id(value):
    with pytest.raises(ConfigurationError, match="names no dataSetId"):
        parse_dataset_reference(value)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("V3", "V3"),
        ("v2", "V2"),
        ("1.0.0", "V1"),
        ("2", "V2"),
        ("", None),
        (None, None),
    ],
)
def test_listing_version_keeps_the_major_number(text, expected):
    assert listing_version(text) == expected


@pytest.mark.parametrize(
    "doi",
    [
        "10.57760/sciencedb.018bv",
        "10.11922/sciencedb.018bv",
        "https://doi.org/10.57760/SCIENCEDB.01GQH",
    ],
)
def test_is_sciencedatabank_doi_accepts_both_prefixes(doi):
    assert is_sciencedatabank_doi(doi)


@pytest.mark.parametrize(
    "doi", ["10.5281/zenodo.3753914", "10.57760/other.1", "eb551586"]
)
def test_is_sciencedatabank_doi_refuses_other_dois(doi):
    assert not is_sciencedatabank_doi(doi)
