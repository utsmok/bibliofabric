"""Parsing of the ``/ref/doctype`` envelope (mocked)."""

from bibliofabric.hal._async.doctypes import parse_doctypes

from ..conftest import doctype_envelope, load_fixture


async def test_list_types_parses_the_nested_envelope(httpx_mock, client):
    httpx_mock.add_response(json=doctype_envelope())
    doctypes = await client.document_types.list_types()
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/ref/doctype"
    assert request.url.params["wt"] == "json"
    assert [doctype.code for doctype in doctypes] == ["ART", "COMM"]
    assert doctypes[0].label == "Article dans une revue"
    assert [child.code for child in doctypes[0].children] == ["ARTREV"]
    assert doctypes[1].children == []


def test_parse_doctypes_accepts_the_live_shape():
    live = load_fixture("doctypes.json")
    body = {
        "response": {
            "result": {
                "doc": [{"str": [record["code"], record["label"]]} for record in live]
            }
        }
    }
    doctypes = parse_doctypes(body)
    assert len(doctypes) == len(live)
    assert all(doctype.children == [] for doctype in doctypes)
