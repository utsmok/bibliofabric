"""The pure helpers: handles out of URLs, and the ``pid/find`` identifier."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.dspace import HARVARD_DASH_BASE_URL, pid_identifier, split_handle

DASH = "https://dash.harvard.edu"
MIT = "https://dspace.mit.edu"
UUID = "eae6ea79-b57e-4c21-a083-29fce1e64186"

URLS = [
    ("https://dspace.mit.edu/handle/1721.1/107991", (MIT, "1721.1/107991")),
    (
        "https://example.org/repo/handle/1721.1/5?show=full",
        ("https://example.org/repo", "1721.1/5"),
    ),
    ("https://nrs.harvard.edu/urn-3:HUL.InstRepos:10976353", (DASH, "1/10976353")),
    ("http://nrs.harvard.edu/urn-3:hul.instrepos:10976353/", (DASH, "1/10976353")),
]
"""Spellings that name their installation in the URL itself."""

WITH_INSTALLATION = [
    ("1721.1/107991", "1721.1/107991"),
    ("hdl:1721.1/107991", "1721.1/107991"),
    ("1/10976353", "1/10976353"),
    ("https://hdl.handle.net/1721.1/107991", "1721.1/107991"),
    ("hdl.handle.net/1721.1/107991", "1721.1/107991"),
]
"""Spellings that carry a handle and no installation."""


@pytest.mark.parametrize(("value", "expected"), URLS)
def test_split_handle_reads_the_installation_from_the_url(value, expected):
    assert split_handle(value) == expected


@pytest.mark.parametrize(("value", "handle"), WITH_INSTALLATION)
def test_split_handle_takes_the_installation_for_a_bare_handle(value, handle):
    assert split_handle(value, base_url=MIT) == (MIT, handle)
    assert split_handle(value, base_url=f"{MIT}/") == (MIT, handle)


@pytest.mark.parametrize("value", [value for value, _ in WITH_INSTALLATION])
def test_split_handle_needs_an_installation_for_a_bare_handle(value):
    with pytest.raises(ConfigurationError, match="names no installation"):
        split_handle(value)


@pytest.mark.parametrize(
    "value", ["", "10.1038/nplants.2016.145", UUID, "https://dspace.mit.edu/", "hdl:"]
)
def test_split_handle_refuses_what_carries_no_handle(value):
    with pytest.raises(ConfigurationError, match="carries no DSpace handle"):
        split_handle(value, base_url=MIT)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        *[(value, f"hdl:{handle}") for value, handle in WITH_INSTALLATION],
        ("https://dspace.mit.edu/handle/1721.1/107991", "hdl:1721.1/107991"),
        ("https://nrs.harvard.edu/urn-3:HUL.InstRepos:10976353", "hdl:1/10976353"),
        ("10.1038/nplants.2016.145", "10.1038/nplants.2016.145"),
        ("doi:10.1038/NPLANTS.2016.145", "10.1038/nplants.2016.145"),
        ("https://doi.org/10.1038/nplants.2016.145", "10.1038/nplants.2016.145"),
    ],
)
def test_pid_identifier(value, expected):
    assert pid_identifier(value) == expected


def test_pid_identifier_refuses_anything_else():
    with pytest.raises(ConfigurationError, match="neither a DSpace handle nor a DOI"):
        pid_identifier(UUID)


def test_the_dash_purl_names_harvard():
    assert HARVARD_DASH_BASE_URL == DASH
