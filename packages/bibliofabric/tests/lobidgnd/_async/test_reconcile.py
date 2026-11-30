"""Reconciliation service: manifest and query batch (mocked)."""

import json
import urllib.parse

from bibliofabric.lobidgnd import ReconcileQuery

from ..conftest import candidate, load_fixture


async def test_manifest_parses_the_service_description(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("reconcile_manifest.json"))

    manifest = await client.reconcile.manifest()

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/gnd/reconcile"
    assert manifest.name == "GND reconciliation for OpenRefine"
    assert manifest.identifier_space == "https://d-nb.info/gnd/"
    assert "0.2" in manifest.versions
    assert manifest.default_types[0].id == "AuthorityResource"
    assert manifest.default_types[1].broader[0].id == "AuthorityResource"


async def test_query_posts_the_queries_form(httpx_mock, client):
    httpx_mock.add_response(json=candidate())

    response = await client.reconcile.query(
        {"q0": ReconcileQuery(query="Goethe", type="Person", limit=3)}
    )

    request = httpx_mock.get_requests()[0]
    assert request.method == "POST"
    assert request.url.path == "/gnd/reconcile"
    assert request.headers["content-type"].startswith(
        "application/x-www-form-urlencoded"
    )
    sent = json.loads(urllib.parse.parse_qs(request.content.decode())["queries"][0])
    assert sent == {"q0": {"query": "Goethe", "type": "Person", "limit": 3}}

    people = response.candidates("q0")
    assert len(people) == 1
    assert people[0].id == "118540238"
    assert people[0].match is True
    assert people[0].type[1].broader[0].id == "Person"


async def test_query_accepts_raw_mappings(httpx_mock, client):
    httpx_mock.add_response(json=candidate("a"))
    response = await client.reconcile.query({"a": {"query": "London"}})
    assert response.candidates("a")[0].id == "118540238"


async def test_query_unknown_key_yields_no_candidates(httpx_mock, client):
    httpx_mock.add_response(json=candidate("q0"))
    response = await client.reconcile.query({"q0": {"query": "Goethe"}})
    assert response.candidates("missing") == []
