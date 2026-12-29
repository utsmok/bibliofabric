"""Pure helpers: id normalization."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.figshare import doi_of, is_figshare_doi, normalize_id


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("35160265", "35160265"),
        (35160265, "35160265"),
        (" 35160265 ", "35160265"),
        ("10.6084/m9.figshare.35160265", "35160265"),
        ("10.6084/M9.FIGSHARE.35160265", "35160265"),
        ("10.25387/g3.8230757", "8230757"),
        ("10.25387/g3.8230757.v1", "8230757"),
        ("https://doi.org/10.25387/g3.8230757", "8230757"),
        ("10.6084/m9.figshare.c.8875204", "8875204"),
        ("https://doi.org/10.6084/m9.figshare.35160265", "35160265"),
        ("https://doi.org/10.6084/m9.figshare.c.8875204", "8875204"),
        ("https://figshare.com/articles/dataset/Phoenix/35160265", "35160265"),
        ("https://figshare.com/articles/35160265", "35160265"),
        ("https://figshare.com/collections/_title/8875204", "8875204"),
        ("https://figshare.com/articles/35160265/", "35160265"),
        ("https://figshare.com/articles/35160265?v=1", "35160265"),
        ("https://figshare.com/articles/dataset/Title/35160265/2", "35160265"),
        ("10.6084/m9.figshare.35160265.v2", "35160265"),
        ("https://doi.org/10.6084/m9.figshare.35160265.v2", "35160265"),
    ],
)
def test_normalize_id_accepts_known_spellings(value, expected):
    assert normalize_id(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "abc",
        "10.6084/m9.figshare.bogus",
        "10.6084/m9.figshare.c.bogus",
        "10.1234/other.123",
        "https://zenodo.org/records/35160265",
        "https://figshare.com/articles/only-a-slug",
    ],
)
def test_normalize_id_rejects_unknown_values(value):
    with pytest.raises(ConfigurationError):
        normalize_id(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("10.25387/g3.8230757.v1", "10.25387/g3.8230757"),
        ("https://doi.org/10.25387/G3.8230757", "10.25387/g3.8230757"),
        ("10.6084/m9.figshare.c.8875204.v3", "10.6084/m9.figshare.c.8875204"),
        ("35160265", None),
        ("https://figshare.com/articles/35160265", None),
        ("https://zenodo.org/records/10.25387/g3.8230757", None),
    ],
)
def test_doi_of_reads_a_doi_without_its_version(value, expected):
    assert doi_of(value) == expected


@pytest.mark.parametrize(
    ("doi", "expected"),
    [
        ("10.6084/m9.figshare.35160265", True),
        ("10.25387/g3.8230757", False),
    ],
)
def test_is_figshare_doi_separates_the_figshare_prefix(doi, expected):
    assert is_figshare_doi(doi) is expected
