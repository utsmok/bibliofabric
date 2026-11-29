"""Unit tests for the bibliofabric.rxiv models and their tolerant field access."""

from bibliofabric.rxiv import (
    ContentStatistic,
    FunderDeclaration,
    Preprint,
    UsageStatistic,
)


def test_content_statistic_maps_missing_markers_to_none():
    record = ContentStatistic.model_validate(
        {"month": "Jan-2013", "year": 2013, "new_papers": "109", "revised_papers": ""}
    )
    assert record.year == 2013
    assert record.new_papers == 109
    assert record.revised_papers is None


def test_content_statistic_keeps_a_year_sent_as_a_string():
    record = ContentStatistic.model_validate({"year": "2019", "new_papers": 5})
    assert record.year == "2019"
    assert record.new_papers == 5


def test_content_statistic_accepts_na_in_any_capitalization():
    record = ContentStatistic.model_validate({"year": " n/a ", "new_papers": "NA"})
    assert record.year is None
    assert record.new_papers is None


def test_usage_statistic_maps_blank_year_to_none():
    record = UsageStatistic.model_validate(
        {"year": "", "abstract_views": "3277367", "pdf_downloads": None}
    )
    assert record.year is None
    assert record.abstract_views == 3277367
    assert record.pdf_downloads is None


def test_preprint_published_doi_treats_missing_markers_as_absent():
    preprint = Preprint.model_validate({"published": "10.1111/pce.71008"})
    assert preprint.published_doi == "10.1111/pce.71008"
    for marker in ("NA", "N/A", "n/a", " n/a ", ""):
        assert Preprint.model_validate({"published": marker}).published_doi is None


def test_preprint_author_list_splits_the_semicolon_string():
    preprint = Preprint.model_validate({"authors": "Kvich, L. A.; Nakamura, S."})
    assert preprint.author_list == ["Kvich, L. A.", "Nakamura, S."]


def test_funder_declaration_reads_the_hyphenated_alias():
    declaration = FunderDeclaration.model_validate({"name": "EC", "id-type": "ROR"})
    assert declaration.id_type == "ROR"
