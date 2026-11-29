"""Request shapes and typed results of the extra read routes.

EntityData, REST suggest, lexeme REST, and the Action utility modules.
"""

import pytest

from bibliofabric import APIError, ConfigurationError, RateLimitError
from bibliofabric.wikidata import WikidataClient

from ..conftest import load_fixture
from .test_request_shape import last_params, last_request

ERROR_BODY = {
    "error": {
        "code": "noparameter",
        "info": 'Unrecognized value for parameter "datatype".',
    }
}
CHECKED = {
    "id": "Q1$00000000-0000-0000-0000-000000000000",
    "mainsnak": {
        "hash": "a" * 40,
        "results": [
            {
                "status": "violation",
                "property": "P31",
                "constraint": {"id": "Q21503250", "type": "Q21503250"},
            }
        ],
    },
}


async def test_entity_data_json_parses_entity(client, httpx_mock):
    httpx_mock.add_response(
        json=load_fixture("entity_data_q42.json"),
        headers={"content-type": "application/json; charset=UTF-8"},
    )
    result = await client.entity_data.get("Q42")
    assert result.format == "json"
    assert result.content_type == "application/json"
    assert result.entity is not None
    assert result.entity.id == "Q42"
    assert result.document is None
    assert last_request(httpx_mock).url.path == "/wiki/Special:EntityData/Q42.json"


async def test_entity_data_ttl_returns_document(client, httpx_mock):
    httpx_mock.add_response(
        text="@prefix wikibase: <http://wikiba.se/ontology#> .",
        headers={"content-type": "text/turtle; charset=UTF-8"},
    )
    result = await client.entity_data.get("Q42", output_format="ttl")
    assert result.entity is None
    assert result.document is not None
    assert result.document.format == "ttl"
    assert result.document.content_type == "text/turtle"
    assert result.document.text.startswith("@prefix")


async def test_entity_data_revision_and_format(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("entity_data_q42.json"))
    await client.entity_data.get("P31", output_format="rdf", revision=2575435918)
    request = last_request(httpx_mock)
    assert request.url.path == "/wiki/Special:EntityData/P31.rdf"
    assert request.url.params["revision"] == "2575435918"


async def test_entity_data_bad_format_rejected_locally(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="format must be one of"):
        await client.entity_data.get("Q42", output_format="nquads")
    assert not httpx_mock.get_requests()


async def test_entity_data_negotiate_follows_entity_route(client, httpx_mock):
    httpx_mock.add_response(
        text="@prefix wikibase: <http://wikiba.se/ontology#> .",
        headers={"content-type": "text/turtle; charset=UTF-8"},
    )
    document = await client.entity_data.negotiate("Q42", accept="text/turtle")
    assert document.content_type == "text/turtle"
    request = last_request(httpx_mock)
    assert request.url.path == "/entity/Q42"
    assert request.headers["accept"] == "text/turtle"


async def test_entity_data_get_keeps_redirected_entity(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("entity_redirect.json"))
    result = await client.entity_data.get("Q3065")
    assert result.id == "Q3065"
    assert result.entity is not None
    assert result.entity.id == "Q2145"


async def test_entity_data_negotiate_uses_base_url(settings, httpx_mock):
    httpx_mock.add_response(
        text="@prefix wikibase: <http://wikiba.se/ontology#> .",
        headers={"content-type": "text/turtle; charset=UTF-8"},
    )
    async with WikidataClient(
        settings=settings, base_url="https://wikidata.example"
    ) as custom_client:
        await custom_client.entity_data.negotiate("Q42", accept="text/turtle")
    request = httpx_mock.get_requests()[-1]
    assert request.url.host == "wikidata.example"
    assert request.url.path == "/entity/Q42"


async def test_suggest_items_request_and_result(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("suggest_items.json"))
    page = await client.items.suggest("einstein", language="en", page_size=3)
    assert "Q937" in [hit.id for hit in page.results]
    hit = next(hit for hit in page.results if hit.id == "Q937")
    assert hit.display_label.value == "Albert Einstein"
    request = last_request(httpx_mock)
    assert request.url.path == "/w/rest.php/wikibase/v1/suggest/items"
    params = dict(request.url.params)
    assert params["q"] == "einstein"
    assert params["language"] == "en"
    assert params["limit"] == "3"


async def test_suggest_properties_request(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("suggest_properties.json"))
    page = await client.properties.suggest("instance", language="en")
    assert page.results
    assert (
        last_request(httpx_mock).url.path
        == "/w/rest.php/wikibase/v1/suggest/properties"
    )


async def test_suggest_blank_query_rejected(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.items.suggest("  ")
    assert not httpx_mock.get_requests()


async def test_lexeme_get_routes_and_parses(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("lexeme_l2.json"))
    lexeme = await client.lexemes.get("L2")
    assert lexeme.lemmas["en"] == "first"
    assert lexeme.lexical_category == "Q1084"
    assert lexeme.language == "Q1860"
    form = lexeme.forms[0]
    assert form.representations["en"] == "firsts"
    assert form.grammatical_features == ["Q146786"]
    assert lexeme.senses[0].glosses["en"].startswith("Element in an ordered list")
    assert (
        last_request(httpx_mock).url.path
        == "/w/rest.php/wikibaselexeme/v0/entities/lexemes/L2"
    )


async def test_lexeme_non_lexeme_id_rejected(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="lexeme id"):
        await client.lexemes.get("Q42")
    assert not httpx_mock.get_requests()


async def test_available_badges(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("badges.json"))
    badges = await client.utilities.available_badges()
    assert "Q17437798" in badges
    params = last_params(httpx_mock)
    assert params["action"] == "wbavailablebadges"
    assert params["format"] == "json"


async def test_format_entities(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("format_entities.json"))
    links = await client.utilities.format_entities(["Q42", "P31"])
    assert links["P31"].startswith("<a ")
    assert last_params(httpx_mock)["ids"] == "Q42|P31"


async def test_format_entities_requires_ids(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.utilities.format_entities([])
    assert not httpx_mock.get_requests()


async def test_format_value(client, httpx_mock):
    httpx_mock.add_response(json={"result": "hello"})
    result = await client.utilities.format_value(
        {"type": "string", "value": "hello"}, "string"
    )
    assert result == "hello"
    params = last_params(httpx_mock)
    assert params["datatype"] == "string"
    assert '"type"' in params["datavalue"]


async def test_parse_value(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("parse_value.json"))
    parsed = await client.utilities.parse_value(["Q42"], datatype="wikibase-item")
    assert parsed[0].raw == "Q42"
    assert parsed[0].type == "wikibase-entityid"
    assert parsed[0].value["id"] == "Q42"
    params = last_params(httpx_mock)
    assert params["action"] == "wbparsevalue"
    assert params["values"] == "Q42"


async def test_suggestions_by_properties(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("suggestions.json"))
    suggestions = await client.utilities.suggestions(property_ids=["P31"], limit=2)
    assert suggestions[0].id == "P17"
    assert suggestions[0].rating
    params = last_params(httpx_mock)
    assert params["action"] == "wbsgetsuggestions"
    assert params["properties"] == "P31"
    assert params["limit"] == "2"


async def test_suggestions_requires_entity_or_properties(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="entity= or property_ids="):
        await client.utilities.suggestions()
    assert not httpx_mock.get_requests()


async def test_check_constraints(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("check_constraints.json"))
    report = await client.utilities.check_constraints(["Q42"])
    checks = next(items for items in report["Q42"].values())
    assert checks[0].id.startswith("Q42$")
    assert checks[0].mainsnak.results[0].status == "bad-parameters"
    assert checks[0].mainsnak.results[0].constraint.type == "Q21502404"
    assert last_params(httpx_mock)["id"] == "Q42"
    assert "entityid" not in last_params(httpx_mock)


async def test_badges_error_body_raises_api_error(client, httpx_mock):
    httpx_mock.add_response(json=ERROR_BODY)
    with pytest.raises(APIError, match="noparameter"):
        await client.utilities.available_badges()


async def test_format_value_error_body_raises_api_error(client, httpx_mock):
    httpx_mock.add_response(json=ERROR_BODY)
    with pytest.raises(APIError, match="noparameter"):
        await client.utilities.format_value({"type": "string", "value": "x"}, "string")


async def test_format_entities_error_body_raises_api_error(client, httpx_mock):
    httpx_mock.add_response(json=ERROR_BODY)
    with pytest.raises(APIError, match="noparameter"):
        await client.utilities.format_entities(["Q42"])


async def test_ratelimited_error_body_raises_rate_limit_error(client, httpx_mock):
    httpx_mock.add_response(
        json={"error": {"code": "ratelimited", "info": "slow down"}}
    )
    with pytest.raises(RateLimitError):
        await client.utilities.available_badges()


@pytest.mark.parametrize(
    ("call", "route"),
    [
        (lambda c: c.claims.get("Q42"), "wbgetclaims"),
        (lambda c: c.sitelinks.get("Q42"), "wbgetentities"),
        (lambda c: c.statements.for_entity("Q42"), "REST statements route"),
    ],
)
async def test_non_object_body_raises_api_error(client, httpx_mock, call, route):
    """A JSON array body raises instead of reading as an empty answer."""
    httpx_mock.add_response(json=["not", "an", "object"])
    with pytest.raises(APIError, match=route):
        await call(client)


async def test_format_entities_chunks_at_50_ids(client, httpx_mock):
    ids = [f"Q{index}" for index in range(1, 52)]
    httpx_mock.add_response(json={"wbformatentities": {}, "success": 1})
    httpx_mock.add_response(json={"wbformatentities": {}, "success": 1})
    await client.utilities.format_entities(ids)
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    first_ids = dict(requests[0].url.params)["ids"].split("|")
    second_ids = dict(requests[1].url.params)["ids"].split("|")
    assert len(first_ids) == 50
    assert len(second_ids) == 1


async def test_check_constraints_chunks_and_merges(client, httpx_mock):
    ids = [f"Q{index}" for index in range(1, 52)]
    httpx_mock.add_response(
        json={"wbcheckconstraints": {"Q1": {"claims": {"P31": [CHECKED]}}}}
    )
    httpx_mock.add_response(json={"wbcheckconstraints": {"Q51": {"claims": {}}}})
    report = await client.utilities.check_constraints(ids)
    assert set(report) == {"Q1", "Q51"}
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert len(dict(requests[0].url.params)["id"].split("|")) == 50


async def test_suggestions_chunks_properties(client, httpx_mock):
    properties = [f"P{index}" for index in range(1, 52)]
    httpx_mock.add_response(json={"search": [{"id": "P17"}], "success": 1})
    httpx_mock.add_response(json={"search": [], "success": 1})
    suggestions = await client.utilities.suggestions(
        entity="Q42", property_ids=properties
    )
    assert [s.id for s in suggestions] == ["P17"]
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert len(dict(requests[0].url.params)["properties"].split("|")) == 50
    assert dict(requests[1].url.params)["properties"].split("|") == ["P51"]
