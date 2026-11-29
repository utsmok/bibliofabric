"""The ``/ra/`` chunk budget and DOI wrapper stripping."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.doi import normalize_doi, strip_doi_form
from bibliofabric.doi.dialect import RA_MAX_PATH_CHARS, ra_chunks


def test_ra_chunks_counts_the_ra_prefix_in_the_budget():
    """Two 1998-character DOIs fit the 4000 budget, but not with ``ra/`` in front."""
    dois = ["10.1000/" + "a" * 1990, "10.1000/" + "b" * 1990]
    assert all(len(doi) == 1998 for doi in dois)
    chunks = ra_chunks(dois)
    assert chunks == dois
    assert all(len(chunk) + len("ra/") <= RA_MAX_PATH_CHARS for chunk in chunks)


def test_ra_chunks_still_packs_short_dois():
    dois = ["10.1038/nature12373", "10.5281/zenodo.1238808"]
    assert ra_chunks(dois) == [",".join(dois)]


def test_strip_doi_form_strips_whitespace_after_the_prefix():
    assert strip_doi_form("doi: 10.1038/nature12373") == "10.1038/nature12373"
    assert normalize_doi("doi: 10.1038/nature12373") == "10.1038/nature12373"


def test_normalize_doi_still_rejects_a_non_doi():
    with pytest.raises(ConfigurationError, match="Not a DOI name"):
        normalize_doi("doi: not-a-doi")
