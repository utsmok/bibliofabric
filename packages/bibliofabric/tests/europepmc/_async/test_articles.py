"""Request shape and response parsing for the per-article routes (mocked)."""

import json

import pytest

from bibliofabric import (
    ConfigurationError,
    NotFoundError,
    ValidationError,
    WithheldError,
)
from bibliofabric.jats import JatsArticle

from ..conftest import (
    FIXTURES,
    citation_record,
    list_envelope,
    lite_record,
    load_fixture,
)


async def test_get_article_by_combined_id(httpx_mock, client):
    httpx_mock.add_response(json=lite_record())

    article = await client.articles.get("MED:23903748")

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/article/MED/23903748"
    assert request.url.params["format"] == "json"
    assert request.url.params["resultType"] == "core"
    assert article.id == "23903748"


async def test_get_article_rejects_bare_ids(client):
    with pytest.raises(ConfigurationError, match="EXT_ID"):
        await client.articles.get("23903748")


@pytest.mark.parametrize(
    ("id", "path"),
    [
        (
            "https://europepmc.org/article/MED/23903748",
            "/europepmc/webservices/rest/article/MED/23903748",
        ),
        (
            "https://europepmc.org/abstract/MED/23903748",
            "/europepmc/webservices/rest/article/MED/23903748",
        ),
        (
            "https://pubmed.ncbi.nlm.nih.gov/23903748/",
            "/europepmc/webservices/rest/article/MED/23903748",
        ),
        (
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC4221854/",
            "/europepmc/webservices/rest/article/PMC/PMC4221854",
        ),
        ("PMC4221854", "/europepmc/webservices/rest/article/PMC/PMC4221854"),
    ],
)
async def test_get_accepts_url_and_accession_id_forms(httpx_mock, client, id, path):
    httpx_mock.add_response(json=lite_record())

    await client.articles.get(id)

    assert httpx_mock.get_requests()[0].url.path == path


async def test_batch_get_is_disabled_and_names_the_alternative(httpx_mock, client):
    with pytest.raises(ConfigurationError, match=r"get\(\) per id"):
        await client.articles.batch_get(["MED:23903748"])
    assert httpx_mock.get_requests() == []


async def test_exists_is_false_on_404(httpx_mock, client):
    httpx_mock.add_response(status_code=404, json={"error": "not found"})
    assert await client.articles.exists("MED:99999999") is False


async def test_exists_probes_with_the_lite_record(httpx_mock, client):
    httpx_mock.add_response(json=lite_record())
    assert await client.articles.exists("MED:23903748") is True
    request = httpx_mock.get_requests()[0]
    assert request.url.params["resultType"] == "lite"


async def test_get_accepts_result_type(httpx_mock, client):
    httpx_mock.add_response(json=lite_record())
    await client.articles.get("MED:23903748", result_type="lite")
    request = httpx_mock.get_requests()[0]
    assert request.url.params["resultType"] == "lite"


def test_client_has_no_search_attribute(client):
    """The search entry points live on client.articles (N3)."""
    assert not hasattr(client, "search")


async def test_references_page_with_page_and_page_size(httpx_mock, client):
    httpx_mock.add_response(
        json=list_envelope([citation_record()], hit_count=22, page=2, page_size=2)
    )

    page = await client.articles.references("MED:23903748", page=2, page_size=2)

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/MED/23903748/references"
    assert request.url.params["page"] == "2"
    assert request.url.params["pageSize"] == "2"
    assert request.url.params["format"] == "json"
    assert page.total == 22
    assert page.page == 2
    assert page.results[0].id == "21574616"


async def test_citations_parse_the_citation_wrapper(httpx_mock, client):
    httpx_mock.add_response(
        json=list_envelope(
            [citation_record(record_id="42955633")],
            wrapper="citationList",
            item="citation",
        )
    )
    page = await client.articles.citations("MED:23903748")
    assert page.results[0].id == "42955633"


async def test_database_links_parse_the_link_wrapper(httpx_mock, client):
    httpx_mock.add_response(
        json=list_envelope(
            [{"accessionId": "Q9Y6K9", "database": "UniProt"}],
            wrapper="databaseLinkList",
            item="databaseLink",
            hit_count=1,
        )
    )
    page = await client.articles.database_links("MED:23903748", page=1, page_size=25)
    assert page.results[0].database == "UniProt"


async def test_data_links_returns_the_envelope(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("data_links.json"))

    response = await client.articles.data_links("MED:23903748")

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/MED/23903748/datalinks"
    categories = {
        category.name: category for category in response.data_link_list.category
    }
    assert "Altmetric" in categories
    links = [
        link
        for category in response.data_link_list.category
        for section in (category.section or [])
        for link in (section.linklist.link if section.linklist else [])
    ]
    link = links[0]
    assert link.target.title == "Nanometre-scale thermometry in a living cell"
    assert link.target.publisher is not None
    assert link.target.publisher.name == "Altmetric"
    assert link.relationship_type.name == "IsReferencedBy"


async def test_labs_links_returns_provider_counts(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("labs_links.json"))
    response = await client.articles.labs_links("MED:23903748")
    assert response.links_count_list.provider[0].provider_name.startswith("BioStudies")


async def test_evaluations_returns_the_envelope(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("evaluations.json"))
    response = await client.articles.evaluations("MED:23903748")
    assert response.evaluation_list.evaluation == []
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/evaluations/MED/23903748"


async def test_full_text_xml_returns_text(httpx_mock, client):
    httpx_mock.add_response(
        content=load_fixture_text("fulltext_snippet.xml"),
        headers={"content-type": "application/xml"},
    )
    document = await client.articles.full_text_xml("PMC13810549")
    assert "<article" in document.xml
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/PMC13810549/fullTextXML"


async def test_full_text_xml_splits_combined_id(httpx_mock, client):
    """A combined id becomes separate path segments, not one encoded segment.

    The route answers an encoded slash inside one segment with an HTML 400
    page (observed live on 2026-11-29), so ``MED/23903748`` must travel as
    ``/MED/23903748``.
    """
    httpx_mock.add_response(content="<article/>")
    await client.articles.full_text_xml("MED/23903748")
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/MED/23903748/fullTextXML"


async def test_book_xml_withheld_answer_is_a_not_found(httpx_mock, client):
    """A record Europe PMC holds but may not serve answers 200 with ``isOpenAccess="N"``."""
    httpx_mock.add_response(
        content=(
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            "<ns4:fullTextXMLBean><fullTextXML><pmId>NBK11637</pmId>"
            "<message>Article is not either Open Access article or a valid NBK/PM ID"
            "</message><isOpenAccess>N</isOpenAccess></fullTextXML>"
            "</ns4:fullTextXMLBean>"
        ),
        headers={"content-type": "application/xml"},
    )
    with pytest.raises(WithheldError) as error:
        await client.articles.book_xml("NBK11637")
    # Every existing caller that catches the 404 error keeps working.
    assert isinstance(error.value, NotFoundError)
    assert error.value.response is not None
    assert error.value.response.status_code == 200


async def test_xml_route_miss_without_open_access_flag_is_not_found(httpx_mock, client):
    httpx_mock.add_response(
        content=(
            "<ns4:fullTextXMLBean><fullTextXML><pmId>PMC1</pmId>"
            "<message>Article is not either Open Access article or a valid NBK/PM ID"
            "</message></fullTextXML></ns4:fullTextXMLBean>"
        ),
        headers={"content-type": "application/xml"},
    )
    with pytest.raises(NotFoundError) as error:
        await client.articles.full_text_xml("PMC1")
    assert not isinstance(error.value, WithheldError)


async def test_full_text_returns_the_typed_article(httpx_mock, client):
    httpx_mock.add_response(
        content=load_fixture_text("fulltext_valid.xml"),
        headers={"content-type": "application/xml"},
    )

    article = await client.articles.full_text("PMC1817752")

    assert isinstance(article, JatsArticle)
    assert article.doi == "10.1371/journal.pone.0000308"
    assert len(article.references) == 37
    assert len(article.supplements) == 4
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/PMC1817752/fullTextXML"
    assert request.headers["Accept"] == "application/xml"


async def test_full_text_rejects_a_non_article_answer(httpx_mock, client):
    httpx_mock.add_response(content="<book/>")
    with pytest.raises(ValidationError, match="root element is 'book'"):
        await client.articles.full_text("PMC13810549")


async def test_supplementary_files_exclude_inline_images_by_default(httpx_mock, client):
    """Without ``includeInlineImage=no`` the route bundles every figure image."""
    httpx_mock.add_response(content=b"PK\x03\x04-zip-bytes")
    bundle = await client.articles.supplementary_files("PMC13810549")
    assert bundle.startswith(b"PK")
    # The live route answers 406 to ``application/octet-stream``.
    request = httpx_mock.get_requests()[0]
    assert request.url.params["includeInlineImage"] == "no"
    assert request.headers["Accept"] == "application/zip"


async def test_supplementary_files_include_inline_images_when_asked(httpx_mock, client):
    httpx_mock.add_response(content=b"PK\x03\x04-zip-bytes")
    await client.articles.supplementary_files("PMC13810549", include_inline_image=True)
    assert httpx_mock.get_requests()[0].url.params["includeInlineImage"] == "true"


async def test_supplementary_files_error_bean_is_withheld(httpx_mock, client):
    """A record that is not open access answers HTTP 200 with an XML stub, not a ZIP."""
    httpx_mock.add_response(
        content=load_fixture_text("supplements_error_bean.xml"),
        headers={"content-type": "application/xml"},
    )
    with pytest.raises(WithheldError, match="not open access") as error:
        await client.articles.supplementary_files("PMC12138863")
    # Every existing caller that catches the 404 error keeps working.
    assert isinstance(error.value, NotFoundError)
    assert error.value.response is not None
    assert error.value.response.status_code == 200


async def test_supplementary_files_other_non_zip_body_is_not_found(httpx_mock, client):
    httpx_mock.add_response(content="<html>maintenance</html>")
    with pytest.raises(NotFoundError) as error:
        await client.articles.supplementary_files("PMC13810549")
    assert not isinstance(error.value, WithheldError)


def load_fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text()


async def test_status_updates_sends_json_body(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("status_updates.json"))

    response = await client.articles.status_updates("PPR:PPR324115")

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/status-update-search"
    assert request.url.params["format"] == "json"
    assert request.headers["Content-Type"].startswith("application/json")
    body = json.loads(request.content)
    assert body == {"ids": [{"src": "PPR", "extId": "PPR324115"}]}
    metrics = response.metrics
    assert metrics is not None
    assert metrics.articles_queried == 30
    articles = response.articles_with_status_update or []
    article = articles[0]
    assert article.src == "PPR"
    assert article.ext_id == "PPR324115"
    assert article.status_updates == ["PUBLISHED_VERSION_AVAILABLE"]
    assert article.links[1].href == "nullMED/35166174"


async def test_status_updates_bare_id_needs_source(client):
    with pytest.raises(ConfigurationError):
        await client.articles.status_updates("PPR324115")


async def test_labs_links_bad_record_raises_validation_error_with_context(
    httpx_mock, client
):
    httpx_mock.add_response(
        json={"linksCountList": {"provider": [{"linksCount": "many"}]}}
    )

    with pytest.raises(ValidationError) as error:
        await client.articles.labs_links("MED:23903748")

    assert error.value.response is not None
    assert error.value.response.status_code == 200
    assert error.value.request is not None


async def test_article_methods_reject_blank_ids(client):
    with pytest.raises(ConfigurationError):
        await client.articles.get("   ")
    with pytest.raises(ConfigurationError):
        await client.articles.full_text_xml("   ")
    with pytest.raises(ConfigurationError):
        await client.articles.full_text("   ")
    with pytest.raises(ConfigurationError):
        await client.articles.book_xml("")
    with pytest.raises(ConfigurationError):
        await client.articles.supplementary_files(" ")
    with pytest.raises(ConfigurationError):
        await client.articles.data_links("MED:")
    with pytest.raises(ConfigurationError):
        await client.articles.labs_links(" ")
    with pytest.raises(ConfigurationError):
        await client.articles.evaluations("")
    with pytest.raises(ConfigurationError):
        await client.articles.status_updates(["MED:23903748", "  "])


async def test_article_paths_are_percent_encoded(httpx_mock, client):
    httpx_mock.add_response(json=lite_record())

    await client.articles.get("MED:10.1038/nature 12373")

    request = httpx_mock.get_requests()[0]
    encoded_path = request.url.raw_path.decode().split("?")[0]
    assert encoded_path == (
        "/europepmc/webservices/rest/article/MED/10.1038%2Fnature%2012373"
    )


async def test_full_text_xml_jats_with_message_element_is_content(httpx_mock, client):
    httpx_mock.add_response(
        content=load_fixture_text("fulltext_message.xml"),
        headers={"content-type": "application/xml"},
    )

    document = await client.articles.full_text_xml("PMC13810549")

    assert "<article" in document.xml
    assert document.message is None  # content, not the miss wrapper
