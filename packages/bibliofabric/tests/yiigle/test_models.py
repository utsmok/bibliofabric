"""Model validation tests against trimmed live payloads."""

from bibliofabric.yiigle import YiigleArticle, article_url

from .conftest import load_fixture

ARTICLE = load_fixture("article.json")
PAGE = load_fixture("search_page.json")


def test_validates_a_full_record():
    article = YiigleArticle.model_validate(ARTICLE)
    assert article.id == 1692842
    assert article.title == "基层医疗卫生机构特色科室建设的策略及思考"
    assert article.journal == "中华全科医师杂志"
    assert article.pub_year == 2026
    assert article.volume == "25"
    assert article.issue == "09"
    assert article.first_page == "1037"
    assert article.last_page == "1043"
    assert article.doi == "10.3760/cma.j.cn114798-20260617-00573"
    assert article.cited_by_count == 0
    assert article.authors[:2] == ["于德华", "侯进"]
    assert article.keywords[0] == "社区卫生服务"
    assert article.oa_mode == "开放阅读"


def test_extra_keys_survive_in_model_extra():
    article = YiigleArticle.model_validate(ARTICLE)
    extra = article.model_extra or {}
    assert "magazineCode" in extra
    assert extra["score"] == ARTICLE["score"]


def test_null_fields_coerce():
    article = YiigleArticle.model_validate(
        {
            **ARTICLE,
            "issn": None,
            "artTitleEn": None,
            "authorNames": None,
            "artificialKeywords": None,
            "citationNum": None,
        }
    )
    assert article.issn == ""
    assert article.title_en == ""
    assert article.authors == []
    assert article.keywords == []
    assert article.cited_by_count == 0


def test_a_string_author_list_coerces_into_a_list():
    article = YiigleArticle.model_validate({**ARTICLE, "authorNames": "张三;李四"})
    assert article.authors == ["张三;李四"]


def test_landing_url_prefers_the_wire_url():
    article = YiigleArticle.model_validate(ARTICLE)
    assert article.landing_url == "https://rs.yiigle.com/cmaid/1692842"


def test_landing_url_is_built_from_the_id_when_missing():
    article = YiigleArticle.model_validate({**ARTICLE, "artUrl": None})
    assert article.landing_url == article_url(ARTICLE["artId"])


def test_a_page_of_records_validates():
    infos = PAGE["data"]["result"]["infos"]
    articles = [YiigleArticle.model_validate(row) for row in infos]
    assert len(articles) == len(infos)
    assert all(article.title for article in articles)
