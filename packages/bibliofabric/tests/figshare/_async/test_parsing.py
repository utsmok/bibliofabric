"""Parsing: fixtures validate, extras are absorbed, dates become datetimes."""

from datetime import datetime

from bibliofabric.figshare import (
    FigshareArticle,
    FigshareCollection,
    FigshareFile,
    FigshareLicense,
)

from ..conftest import load_fixture

ARTICLE_PAYLOAD = load_fixture("article")
COLLECTION_PAYLOAD = load_fixture("collection")
FILES_LISTING = load_fixture("files_list")


def test_article_parses_dates_and_license():
    got = FigshareArticle.model_validate(ARTICLE_PAYLOAD)
    assert isinstance(got.created_date, datetime)
    assert got.created_date.tzinfo is not None
    timeline = got.timeline
    assert timeline is not None and isinstance(timeline.posted, datetime)
    assert got.license is not None
    assert got.license.name == ARTICLE_PAYLOAD["license"]["name"]
    assert got.files is not None
    assert got.files[0].id == ARTICLE_PAYLOAD["files"][0]["id"]


def test_article_absorbs_undocumented_keys():
    payload = {**ARTICLE_PAYLOAD, "brand_new_field": {"nested": [1]}}
    got = FigshareArticle.model_validate(payload)
    assert got.model_extra is not None
    assert got.model_extra["brand_new_field"] == {"nested": [1]}


def test_undefined_mimetype_stays_a_string():
    entry = {**FILES_LISTING[0], "mimetype": "undefined"}
    got = FigshareFile.model_validate(entry)
    assert got.mimetype == "undefined"


def test_folder_structure_accepts_dict_or_str():
    for value in ({}, "data/", None):
        payload = {**ARTICLE_PAYLOAD, "folder_structure": value}
        FigshareArticle.model_validate(payload)


def test_collection_parses_slim_and_detail():
    slim = load_fixture("collections_page")[0]
    got = FigshareCollection.model_validate(slim)
    assert got.articles_count is None
    detail = FigshareCollection.model_validate(COLLECTION_PAYLOAD)
    assert detail.articles_count == COLLECTION_PAYLOAD["articles_count"]
    assert detail.articles_count is not None


def test_license_parses():
    got = FigshareLicense.model_validate(load_fixture("licenses")[0])
    assert got.value == 1
    assert got.name == "CC BY 4.0"
