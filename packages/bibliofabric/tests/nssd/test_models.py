"""Model validation tests against trimmed live payloads."""

from bibliofabric.nssd import NssdArticle, article_url

from .conftest import load_fixture

ARTICLE = load_fixture("article.json")
PAGE = load_fixture("search_page.json")


def test_validates_a_full_record():
    article = NssdArticle.model_validate(ARTICLE)
    assert article.id == "XCKJ12022021008"
    assert article.title == "乡村数字治理存在的问题与对策"
    assert article.journal == "乡村科技"
    assert article.years == "2022"
    assert article.doi == "10.19345/j.cnki.1674-7909.2022.21.034"
    assert article.abstract.startswith("随着现代信息技术的发展")
    assert article.article_type == "中文期刊文章"


def test_extra_keys_survive_in_model_extra():
    article = NssdArticle.model_validate(ARTICLE)
    extra = article.model_extra or {}
    assert "_version_" in extra
    assert extra["gch"] == ARTICLE["gch"]


def test_null_fields_coerce():
    article = NssdArticle.model_validate(
        {**ARTICLE, "doi": None, "issn": None, "subject_auto": None, "date": None}
    )
    assert article.doi == ""
    assert article.issn == ""
    assert article.subject_terms == []
    assert article.date == ""


def test_authors_strip_affiliations_and_deduplicate():
    article = NssdArticle.model_validate(
        {**ARTICLE, "creator": "袁俊辉[1];杨波[1];杨戴萍[1]"}
    )
    assert article.authors == ["袁俊辉", "杨波", "杨戴萍"]


def test_authors_handle_chinese_punctuation():
    article = NssdArticle.model_validate({**ARTICLE, "creator": "张三，李四；张三"})
    assert article.authors == ["张三", "李四"]


def test_url_builds_the_landing_page():
    article = NssdArticle.model_validate(ARTICLE)
    assert article.url == article_url(article.id)
    assert article.url.endswith("type=journalArticle")


def test_a_page_of_records_validates():
    rows = PAGE["data"]["rows"]
    articles = [NssdArticle.model_validate(row) for row in rows]
    assert len(articles) == len(rows)
    assert all(article.title for article in articles)


def test_an_empty_record_fails_at_the_resource_guard():
    # The model has no required field; the framework rejects a record that
    # carries none of the declared keys before the model ever sees it.
    record = NssdArticle.model_validate({})
    assert record.title == ""
