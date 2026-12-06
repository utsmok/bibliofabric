"""Unit tests for the bibliofabric.rxiv models and their tolerant field access."""

import datetime

import pytest

from bibliofabric.rxiv import (
    ContentStatistic,
    FunderDeclaration,
    Preprint,
    PublishedArticle,
    UsageStatistic,
)


@pytest.mark.parametrize(
    ("model", "payload", "expected"),
    [
        pytest.param(
            ContentStatistic,
            {
                "month": "Jan-2013",
                "year": 2013,
                "new_papers": "109",
                "revised_papers": "",
            },
            {"year": 2013, "new_papers": 109, "revised_papers": None},
            id="content",
        ),
        pytest.param(
            UsageStatistic,
            {"year": "", "abstract_views": "3277367", "pdf_downloads": None},
            {"year": None, "abstract_views": 3277367, "pdf_downloads": None},
            id="usage",
        ),
    ],
)
def test_statistic_fields_map_markers_and_numeric_strings(model, payload, expected):
    record = model.model_validate(payload)
    for field, value in expected.items():
        assert getattr(record, field) == value


@pytest.mark.parametrize(
    ("model", "payload", "expected"),
    [
        pytest.param(
            ContentStatistic,
            {"year": "2019", "new_papers": 5},
            {"year": 2019, "new_papers": 5},
            id="content",
        ),
        pytest.param(
            UsageStatistic,
            {"year": "2020", "abstract_views": "10"},
            {"year": 2020, "abstract_views": 10},
            id="usage",
        ),
    ],
)
def test_statistic_fields_coerce_numeric_strings(model, payload, expected):
    record = model.model_validate(payload)
    for field, value in expected.items():
        assert getattr(record, field) == value


@pytest.mark.parametrize(
    ("model", "payload", "field", "expected"),
    [
        pytest.param(
            Preprint,
            {"date": "2018-06-05"},
            "date",
            datetime.date(2018, 6, 5),
            id="preprint-date",
        ),
        pytest.param(
            PublishedArticle,
            {"preprint_date": "2021-04-29", "published_date": "2022-01-14"},
            "preprint_date",
            datetime.date(2021, 4, 29),
            id="article-preprint-date",
        ),
        pytest.param(
            PublishedArticle,
            {"preprint_date": "2021-04-29", "published_date": "2022-01-14"},
            "published_date",
            datetime.date(2022, 1, 14),
            id="article-published-date",
        ),
    ],
)
def test_date_fields_parse_iso_strings(model, payload, field, expected):
    assert getattr(model.model_validate(payload), field) == expected


@pytest.mark.parametrize(
    ("model", "payload", "field", "expected"),
    [
        pytest.param(
            Preprint,
            {"date": "2026-8-17"},
            "date",
            datetime.date(2026, 8, 17),
            id="preprint-date",
        ),
        pytest.param(
            PublishedArticle,
            {"preprint_date": "2026-1-5", "published_date": "2026-12-3"},
            "preprint_date",
            datetime.date(2026, 1, 5),
            id="article-preprint-date",
        ),
        pytest.param(
            PublishedArticle,
            {"preprint_date": "2026-1-5", "published_date": "2026-12-3"},
            "published_date",
            datetime.date(2026, 12, 3),
            id="article-published-date",
        ),
    ],
)
def test_date_fields_parse_unpadded_iso_strings(model, payload, field, expected):
    assert getattr(model.model_validate(payload), field) == expected


@pytest.mark.parametrize(
    ("model", "payload", "fields"),
    [
        pytest.param(Preprint, {"date": "NA"}, ("date",), id="preprint-na"),
        pytest.param(Preprint, {"date": "N/A"}, ("date",), id="preprint-n-a"),
        pytest.param(Preprint, {"date": "n/a"}, ("date",), id="preprint-lowercase-n-a"),
        pytest.param(Preprint, {"date": " n/a "}, ("date",), id="preprint-padded-n-a"),
        pytest.param(Preprint, {"date": ""}, ("date",), id="preprint-empty"),
        pytest.param(
            PublishedArticle,
            {"preprint_date": "NA", "published_date": ""},
            ("preprint_date", "published_date"),
            id="article",
        ),
    ],
)
def test_date_fields_map_missing_markers_to_none(model, payload, fields):
    record = model.model_validate(payload)
    for field in fields:
        assert getattr(record, field) is None


def test_preprint_date_rejects_a_non_iso_value():
    with pytest.raises(ValueError):
        Preprint.model_validate({"date": "06/05/2018"})


def test_content_statistic_accepts_na_in_any_capitalization():
    record = ContentStatistic.model_validate({"year": " n/a ", "new_papers": "NA"})
    assert record.year is None
    assert record.new_papers is None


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
