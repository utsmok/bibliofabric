"""Tests for the pure reference models and matching helpers."""

import pytest

from bibliofabric.references.matching import (
    compare,
    normalize_title,
    score,
    title_similarity,
)
from bibliofabric.references.models import (
    WorkFields,
    family_name,
    family_names,
    parse_citation,
)
from bibliofabric.references.results import worst_label


def test_reference_input_requires_doi_or_title() -> None:
    with pytest.raises(ValueError, match="DOI or a title"):
        parse_citation("")


def test_reference_input_normalizes_the_doi() -> None:
    reference = parse_citation("Something. https://doi.org/10.1038/Nature12373. 2013.")
    assert reference.doi == "10.1038/nature12373"
    assert reference.year == 2013


def test_parse_citation_expects_authors_before_the_year() -> None:
    citation = (
        "Kucsko, G., Maurer, P. C., & Yao, N. Y. (2013). Nanometre-scale "
        "thermometry in a living cell. Nature, 500, 54-58."
    )
    reference = parse_citation(citation)
    assert reference.doi is None
    assert reference.title == "Nanometre-scale thermometry in a living cell"
    assert family_names(reference.authors) == ("kucsko", "maurer", "yao")
    assert reference.year == 2013
    assert reference.venue == "Nature"


def test_parse_citation_takes_a_doi_reference_whole() -> None:
    reference = parse_citation("https://doi.org/10.1038/nature12373")
    assert reference.doi == "10.1038/nature12373"
    assert reference.title is None
    assert reference.year is None
    assert parse_citation("10.7717/peerj.4375").title is None


def test_parse_citation_splits_after_a_dangling_initial() -> None:
    reference = parse_citation(
        "Piwowar, H., Priem, J., & Larivière, V. The state of OA. PeerJ. 2018."
    )
    assert family_names(reference.authors) == ("piwowar", "priem", "larivière")
    assert reference.title == "The state of OA"
    assert reference.year == 2018


def test_parse_citation_keeps_et_al_with_the_authors() -> None:
    reference = parse_citation(
        "Smith, J.P., Jones, A.B., et al. A study of open access. 2014. PLOS ONE."
    )
    assert family_names(reference.authors) == ("smith", "jones")
    assert reference.title == "A study of open access"
    assert reference.year == 2014
    assert reference.venue == "PLOS ONE"


def test_parse_citation_splits_before_a_one_letter_title_word() -> None:
    reference = parse_citation("Lariviere, V. A study of open access. 2014. PLOS ONE.")
    assert family_names(reference.authors) == ("lariviere",)
    assert reference.title == "A study of open access"
    assert reference.venue == "PLOS ONE"


def test_family_name_handles_both_name_orders() -> None:
    assert family_name("Kucsko, G.") == "kucsko"
    assert family_name("G. Kucsko Jr.") == "kucsko"
    assert family_name("Maurer") == "maurer"


def test_family_names_deduplicate() -> None:
    assert family_names(["Kucsko, G.", "G. Kucsko", ""]) == ("kucsko",)


def test_title_similarity_ignores_case_and_punctuation() -> None:
    assert (
        title_similarity("A Living-Cell Thermometer!", "a living cell thermometer")
        == 1.0
    )
    assert title_similarity("one", "two") < 0.5


def test_normalize_title_collapses_punctuation() -> None:
    assert (
        normalize_title("Nanometre-Scale: Thermometry") == "nanometre scale thermometry"
    )


def test_score_renormalizes_over_claimed_fields() -> None:
    claimed = WorkFields(source="reference", title="Same title", year=2013)
    found = WorkFields(source="crossref", title="Same title", year=2014)
    # A one-year gap scores 0.5 of the year weight; the title part is exact.
    assert score(claimed, found) == pytest.approx(0.9)


def test_compare_flags_missing_author_as_major_and_year_as_minor() -> None:
    expected = WorkFields(
        source="reference",
        title="Same title",
        authors=("kucsko", "maurer"),
        year=2013,
        venue="Nature",
    )
    found = WorkFields(
        source="crossref",
        title="Same title",
        authors=("kucsko",),
        year=2014,
        venue="Nature",
    )
    discrepancies = compare(expected, found)
    assert [(item.field, item.severity) for item in discrepancies] == [
        ("authors", "major"),
        ("year", "minor"),
    ]
    assert worst_label(discrepancies) == "major"


def test_compare_ignores_unclaimed_fields() -> None:
    expected = WorkFields(source="reference", title="Same title")
    found = WorkFields(
        source="openalex", title="Same title", year=1999, venue="Unknown Venue"
    )
    assert compare(expected, found) == ()
    assert worst_label(()) is None
