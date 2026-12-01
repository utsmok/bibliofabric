"""Pure helpers: id normalization."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.figshare import normalize_id


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("35160265", "35160265"),
        (35160265, "35160265"),
        (" 35160265 ", "35160265"),
        ("10.6084/m9.figshare.35160265", "35160265"),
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
