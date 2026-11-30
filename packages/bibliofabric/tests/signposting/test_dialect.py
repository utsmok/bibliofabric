"""Dialect helpers: DOI names, DOI paths, landing page URLs."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.signposting import DOI_BASE_URL, normalize_doi
from bibliofabric.signposting.dialect import doi_path, landing_url


def test_normalize_doi_accepts_the_common_spellings():
    assert normalize_doi("10.34894/SRSB8I") == "10.34894/SRSB8I"
    assert normalize_doi(" https://doi.org/10.34894/SRSB8I ") == "10.34894/SRSB8I"
    assert normalize_doi("http://dx.doi.org/10.34894/SRSB8I") == "10.34894/SRSB8I"
    assert normalize_doi("doi:10.34894/SRSB8I") == "10.34894/SRSB8I"
    assert normalize_doi("info:doi:10.34894/SRSB8I") == "10.34894/SRSB8I"


def test_normalize_doi_encodes_wrapped_special_characters():
    assert normalize_doi("https://doi.org/10.1000/res%23test") == "10.1000/res#test"


@pytest.mark.parametrize(
    "value",
    ["", "nonsense", "10.34894", "https://example.org/10.34894/SRSB8I"],
)
def test_normalize_doi_rejects_non_doi_names(value):
    with pytest.raises(ConfigurationError, match="Not a DOI name"):
        normalize_doi(value)


def test_doi_path_encodes_the_characters_the_proxy_requires():
    assert doi_path("10.1000/res#test") == "10.1000/res%23test"
    assert doi_path("10.34894/SRSB8I") == "10.34894/SRSB8I"


def test_landing_url_accepts_absolute_urls():
    assert (
        landing_url(" https://dataverse.nl/dataset.xhtml?persistentId=doi:10.1/x ")
        == "https://dataverse.nl/dataset.xhtml?persistentId=doi:10.1/x"
    )
    assert landing_url("http://example.org/page") == "http://example.org/page"


@pytest.mark.parametrize(
    "value", ["", "example.org/page", "/relative", "doi:10.34894/SRSB8I"]
)
def test_landing_url_rejects_everything_else(value):
    with pytest.raises(ConfigurationError):
        landing_url(value)


def test_the_only_fixed_base_url_is_the_doi_proxy():
    assert DOI_BASE_URL == "https://doi.org"
