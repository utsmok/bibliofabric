"""Request shape tests: paths, query parameters, and error mapping."""

import pytest

from bibliofabric import ConfigurationError, NotFoundError, ValidationError
from bibliofabric.mirabel import AccesRevueFilters, TitreFilters

from ..conftest import load_fixture

REDIRECTION = load_fixture("redirection.json")
TITRE_DETAIL = load_fixture("titre_detail.json")
TITRES_LIST = load_fixture("titres_list.json")
REVUE_DETAIL = load_fixture("revue_detail.json")
EDITEUR_DETAIL = load_fixture("editeur_detail.json")
ACCES_LIST = load_fixture("acces_list.json")
THEMES_LIST = load_fixture("themes_list.json")
THEMES_GRAPPE = load_fixture("themes_grappe.json")
ERREUR = load_fixture("erreur.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_path(httpx_mock) -> str:
    """Return the request path without the ``/api`` base prefix."""
    return last_request(httpx_mock).url.path.removeprefix("/api")


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_search_without_page_sends_offset_zero(client, httpx_mock):
    httpx_mock.add_response(json=TITRES_LIST)
    await client.titres.search()
    assert last_path(httpx_mock) == "/titres"
    assert last_params(httpx_mock) == {"offset": "0"}


async def test_search_page_two_sends_offset_1000(client, httpx_mock):
    httpx_mock.add_response(json=TITRES_LIST)
    await client.titres.search(page=2)
    assert last_params(httpx_mock) == {"offset": "1000"}


async def test_search_serializes_filters(client, httpx_mock):
    httpx_mock.add_response(json=TITRES_LIST)
    await client.titres.search(
        TitreFilters(actif=True, issn=["1660-7880", "1762-3162"], titre="monde")
    )
    assert last_params(httpx_mock) == {
        "offset": "0",
        "actif": "1",
        "issn": "1660-7880,1762-3162",
        "titre": "monde",
    }


async def test_search_rejects_query_and_page_size(client):
    with pytest.raises(ConfigurationError):
        await client.titres.search(query="monde")
    with pytest.raises(ConfigurationError):
        await client.titres.search(page_size=10)


async def test_search_rejects_unknown_filter_fields(client):
    with pytest.raises(ValueError):
        TitreFilters(what=1)


async def test_count_is_unavailable(client):
    with pytest.raises(ConfigurationError, match="count"):
        await client.titres.count()


async def test_first_fetches_one_fixed_window(client, httpx_mock):
    httpx_mock.add_response(json=TITRES_LIST)
    titre = await client.titres.first(TitreFilters(issn="1660-7880"))
    assert titre is not None
    assert last_params(httpx_mock) == {"offset": "0", "issn": "1660-7880"}
    assert len(httpx_mock.get_requests()) == 1
    with pytest.raises(ConfigurationError, match="page_size"):
        await client.titres.first(page_size=5)


async def test_iterate_walks_the_offset_windows(client, httpx_mock):
    httpx_mock.add_response(json=TITRES_LIST)
    httpx_mock.add_response(json=[])
    records = [record async for record in client.titres.iterate()]
    assert len(records) == 1
    requests = httpx_mock.get_requests()
    assert [request.url.params["offset"] for request in requests] == ["0", "1000"]


async def test_iterate_limit_stops_early(client, httpx_mock):
    records = [record async for record in client.titres.iterate(limit=0)]
    assert records == []
    assert httpx_mock.get_requests() == []


async def test_batch_get_sends_one_comma_joined_id_filter(client, httpx_mock):
    fixture_id = str(TITRES_LIST[0]["id"])
    httpx_mock.add_response(json=TITRES_LIST)
    result = await client.titres.batch_get([fixture_id, "72"])
    assert last_params(httpx_mock)["id"] == f"{fixture_id},72"
    assert set(result) == {fixture_id}


async def test_batch_get_rejects_other_fields(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="'id'"):
        await client.titres.batch_get(["14"], field="issn")
    assert httpx_mock.get_requests() == []


async def test_get_titre_by_id(client, httpx_mock):
    httpx_mock.add_response(json=TITRE_DETAIL)
    titre = await client.titres.get(14)
    assert last_path(httpx_mock) == "/titres/14"
    assert titre.id == 14
    assert titre.issn_values == ["1660-7880"]


async def test_get_follows_a_merged_id_redirect(client, httpx_mock):
    httpx_mock.add_response(status_code=301, json=REDIRECTION)
    httpx_mock.add_response(json=TITRE_DETAIL)
    titre = await client.titres.get(13)
    assert titre.id == 14
    paths = [
        request.url.path.removeprefix("/api") for request in httpx_mock.get_requests()
    ]
    assert paths == ["/titres/13", "/titres/14"]


async def test_get_unknown_id_raises(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json=ERREUR)
    with pytest.raises(NotFoundError):
        await client.titres.get(999999999)


async def test_get_rejects_select(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="select"):
        await client.titres.get(14, select=["titre"])
    assert httpx_mock.get_requests() == []


async def test_search_raises_on_a_failed_record(client, httpx_mock):
    bad = dict(TITRES_LIST[0])
    bad["issns"] = "not-a-list"
    httpx_mock.add_response(json=[bad])
    with pytest.raises(ValidationError):
        await client.titres.search()


async def test_search_skips_bad_records(client, httpx_mock):
    bad = dict(TITRES_LIST[0])
    bad["issns"] = "not-a-list"
    httpx_mock.add_response(json=[bad])
    failures = []
    page = await client.titres.search(on_error="skip", failures=failures)
    assert page.results == []
    assert len(failures) == 1


async def test_get_revue_by_id(client, httpx_mock):
    httpx_mock.add_response(json=REVUE_DETAIL)
    revue = await client.revues.get(3221)
    assert last_path(httpx_mock) == "/revues/3221"
    assert revue.latest_titre is not None


async def test_revue_routes_other_than_get_are_unsupported(client):
    with pytest.raises(ConfigurationError, match="get"):
        await client.revues.search()
    with pytest.raises(ConfigurationError):
        await client.revues.count()


async def test_get_editeur_by_id(client, httpx_mock):
    httpx_mock.add_response(json=EDITEUR_DETAIL)
    detail = await client.editeurs.get(64)
    assert last_path(httpx_mock) == "/editeurs/64"
    assert detail.editeur.id == 64
    assert detail.relations_titres


async def test_get_editeur_by_idref(client, httpx_mock):
    httpx_mock.add_response(json=EDITEUR_DETAIL)
    detail = await client.editeurs.by_idref("029524989")
    assert last_path(httpx_mock) == "/editeurs/idref/029524989"
    assert detail.editeur.id == 64


async def test_by_revue_requires_a_criterion(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="criterion"):
        await client.acces.by_revue()
    with pytest.raises(ConfigurationError, match="criterion"):
        await client.acces.by_revue(AccesRevueFilters())
    assert httpx_mock.get_requests() == []


async def test_by_revue_sends_the_filters(client, httpx_mock):
    httpx_mock.add_response(json=ACCES_LIST)
    acces = await client.acces.by_revue(
        AccesRevueFilters(issn=["1169-1018"], revueid=[3, 4])
    )
    assert last_path(httpx_mock) == "/acces/revue"
    assert last_params(httpx_mock) == {
        "issn": "1169-1018",
        "revueid": "3,4",
    }
    assert acces[0].ressourceid is not None


async def test_by_titre_sends_the_filters(client, httpx_mock):
    httpx_mock.add_response(json=ACCES_LIST)
    await client.acces.by_titre({"issn": "1660-7880", "actif": True})
    assert last_path(httpx_mock) == "/acces/titres"
    assert last_params(httpx_mock) == {"issn": "1660-7880", "actif": "1"}


async def test_by_titre_passes_the_partner_key(client, httpx_mock):
    httpx_mock.add_response(json=ACCES_LIST)
    await client.acces.by_titre({"issn": "1660-7880"}, partner_key="secret")
    assert last_params(httpx_mock)["partenaire"] == "secret"


async def test_acces_generic_operations_are_unsupported(client):
    with pytest.raises(ConfigurationError, match="by_revue"):
        await client.acces.search()
    with pytest.raises(ConfigurationError):
        await client.acces.get(14)


async def test_themes_search_answers_the_taxonomy(client, httpx_mock):
    httpx_mock.add_response(json=THEMES_LIST)
    page = await client.themes.search()
    assert last_path(httpx_mock) == "/themes"
    assert len(page.results) == 3
    assert page.total is None


async def test_themes_first_returns_the_root_of_the_tree(client, httpx_mock):
    httpx_mock.add_response(json=THEMES_LIST)
    theme = await client.themes.first()
    assert theme is not None
    assert last_path(httpx_mock) == "/themes"
    assert "page_size" not in last_params(httpx_mock)


async def test_themes_first_rejects_page_size(client):
    with pytest.raises(ConfigurationError, match="page_size"):
        await client.themes.first(page_size=5)


async def test_theme_anchored_routes(client, httpx_mock):
    httpx_mock.add_response(json=THEMES_LIST)
    httpx_mock.add_response(json=THEMES_LIST)
    themes = await client.themes.by_revue(88)
    assert last_path(httpx_mock) == "/themes/revue/88"
    assert themes
    await client.themes.by_titre(14)
    assert last_path(httpx_mock) == "/themes/titre/14"


async def test_by_grappe_sends_the_partner_key(client, httpx_mock):
    httpx_mock.add_response(json=THEMES_GRAPPE)
    result = await client.themes.by_grappe(1, partner_key="secret")
    assert last_path(httpx_mock) == "/themes/grappe/1"
    assert last_params(httpx_mock) == {"partenaire": "secret"}
    assert result[0].themes


async def test_mes_requires_a_partner_key(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="MIRABEL_PARTNER_KEY"):
        await client.mes.acces()
    with pytest.raises(ConfigurationError):
        await client.mes.titres()
    assert httpx_mock.get_requests() == []


async def test_mes_acces_sends_the_key(client, httpx_mock):
    httpx_mock.add_response(json=ACCES_LIST)
    acces = await client.mes.acces(possession=True, partner_key="secret")
    assert last_path(httpx_mock) == "/mes/acces"
    assert last_params(httpx_mock) == {"partenaire": "secret", "possession": "1"}
    assert acces


async def test_mes_acces_changes_sends_depuis(client, httpx_mock):
    httpx_mock.add_response(
        json={"creations": [], "modifications": [], "suppressions": [5, 6]}
    )
    changes = await client.mes.acces_changes(
        "2019-01-20 12:30:00", partner_key="secret"
    )
    assert last_path(httpx_mock) == "/mes/acces/changes"
    assert last_params(httpx_mock) == {
        "partenaire": "secret",
        "depuis": "2019-01-20 12:30:00",
    }
    assert changes.suppressions == [5, 6]


async def test_mes_titres_sends_ressourceid(client, httpx_mock):
    httpx_mock.add_response(json=TITRES_LIST)
    titres = await client.mes.titres(ressourceid=3, partner_key="secret")
    assert last_path(httpx_mock) == "/mes/titres"
    assert last_params(httpx_mock) == {"partenaire": "secret", "ressourceid": "3"}
    assert titres
