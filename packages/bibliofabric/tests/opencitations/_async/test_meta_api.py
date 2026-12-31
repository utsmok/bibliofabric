"""Outgoing request shape and row handling of the Meta API client."""

import pytest

from bibliofabric import ConfigurationError, ValidationError

from ..conftest import load_fixture, load_fixture_json


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


async def test_metadata_request_and_row(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture_json("metadata.json"))
    rows = await client.meta.metadata("doi:10.1007/978-1-4020-9632-7")
    request = last_request(httpx_mock)
    assert request.url.path == "/meta/v1/metadata/doi:10.1007/978-1-4020-9632-7"
    assert request.headers["accept"] == "application/json"
    assert rows[0].publisher.startswith("Springer Science")
    assert rows[0].identifiers[1].scheme == "isbn"


async def test_metadata_packs_several_ids_with_double_underscore(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture_json("metadata_multi.json"))
    ids = ["doi:10.1108/jd-12-2013-0166", "doi:10.1016/j.websem.2012.08.001"]
    rows = await client.meta.metadata(ids)
    assert (
        last_request(httpx_mock).url.path
        == "/meta/v1/metadata/doi:10.1108/jd-12-2013-0166__doi:10.1016/j.websem.2012.08.001"
    )
    assert len(rows) == 2
    assert rows[1].title.startswith("Setting Our Bibliographic")


async def test_metadata_accepts_a_packed_string(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture_json("empty.json"))
    await client.meta.metadata("doi:a__omid:br/1")
    assert last_request(httpx_mock).url.path == "/meta/v1/metadata/doi:a__omid:br/1"


async def test_metadata_encodes_each_id_of_a_list(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture_json("empty.json"))
    await client.meta.metadata(["doi:10.1000/a#1", "pmid:12?3"])
    request = last_request(httpx_mock)
    assert request.url.path == "/meta/v1/metadata/doi:10.1000/a#1__pmid:12?3"
    assert (
        request.url.raw_path
        == b"/meta/v1/metadata/doi:10.1000/a%231__pmid:12%3F3?format=json"
    )


async def test_metadata_with_require_and_filter(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture_json("metadata_single.json"))
    rows = await client.meta.metadata(
        "doi:10.1108/jd-12-2013-0166",
        require=["title", "author"],
        filters="title:References",
    )
    params = last_request(httpx_mock).url.params
    assert params.get_list("require") == ["title", "author"]
    assert params["filter"] == "title:References"
    assert rows[0].volume == "71"


async def test_metadata_unknown_id_answers_empty_list(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture_json("empty.json"))
    assert await client.meta.metadata("doi:10.9999/nonexistent.000") == []


@pytest.mark.parametrize(
    ("call", "value"),
    [
        pytest.param("metadata", "handle:1234", id="metadata"),
        pytest.param("by_author", "doi:10.1038/nature12373", id="by_author"),
    ],
)
async def test_meta_rejects_unsupported_schemes(client, call, value):
    with pytest.raises(ConfigurationError, match="unsupported scheme"):
        await getattr(client.meta, call)(value)


async def test_metadata_rejects_an_empty_id_list(client):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.meta.metadata([])


async def test_metadata_rejects_an_empty_id_in_a_list(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.meta.metadata(["doi:10.1000/a", " "])
    assert not httpx_mock.get_requests()


async def test_metadata_accepts_bare_dois(client, httpx_mock):
    for _ in range(3):
        httpx_mock.add_response(json=load_fixture_json("empty.json"))
    await client.meta.metadata("10.1038/nature12373")
    await client.meta.metadata("10.1000/a#1")
    await client.meta.metadata("10.1000/a__pmid:12?3")
    paths = [request.url.raw_path for request in httpx_mock.get_requests()]
    assert paths[0] == b"/meta/v1/metadata/doi:10.1038/nature12373?format=json"
    assert paths[1] == b"/meta/v1/metadata/doi:10.1000/a%231?format=json"
    assert paths[2] == b"/meta/v1/metadata/doi:10.1000/a__pmid:12%3F3?format=json"


async def test_author_and_editor_person_ids(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture_json("author.json"))
    httpx_mock.add_response(json=load_fixture_json("editor.json"))
    authored = await client.meta.by_author("orcid:0000-0002-8420-0696")
    assert last_request(httpx_mock).url.path == (
        "/meta/v1/author/orcid:0000-0002-8420-0696"
    )
    assert last_request(httpx_mock).url.params["format"] == "json"
    edited = await client.meta.by_editor("orcid:0000-0003-2098-4759")
    assert (
        last_request(httpx_mock).url.path == "/meta/v1/editor/orcid:0000-0003-2098-4759"
    )
    assert [row.pub_date for row in authored] == ["2025-07-30", "2025"]
    assert all("orcid:0000-0002-8420-0696" in row.author for row in authored)
    assert edited[0].editors


async def test_a_metadata_row_that_fails_validation_raises(client, httpx_mock):
    httpx_mock.add_response(json=[{"title": "no id field"}])
    with pytest.raises(ValidationError, match="Failed to validate MetadataRecord"):
        await client.meta.metadata("doi:10.1000/a")


async def test_metadata_csv_parses_into_the_same_model(client, httpx_mock):
    httpx_mock.add_response(
        text=load_fixture("metadata.csv"),
        headers={"content-type": "text/csv; charset=utf-8"},
    )
    rows = await client.meta.metadata(
        "doi:10.1007/978-1-4020-9632-7",
        output_format="csv",
        sort="asc(pub_date)",
    )
    url = last_request(httpx_mock).url
    assert url.params["sort"] == "asc(pub_date)"
    assert url.params["format"] == "csv"
    assert rows[0].type == "book"
    assert rows[0].editors[0].startswith("Allan, Catherine")


async def test_metadata_chunks_a_long_id_list(client, httpx_mock):
    """A list too long for one URL travels as several ordered requests."""
    ids = [f"pmid:{1000000 + i}" for i in range(400)]
    httpx_mock.add_response(json=load_fixture_json("empty.json"))
    httpx_mock.add_response(json=load_fixture_json("metadata.json"))
    rows = await client.meta.metadata(ids)
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    first, second = sorted(request.url.path for request in requests)
    assert first.startswith("/meta/v1/metadata/pmid:1000000__")
    assert second.startswith("/meta/v1/metadata/pmid:")
    assert len(first) < 4096 and len(second) < 4096
    assert "pmid:1000399" in second
    # The rows follow request order: the second chunk carries the row.
    assert len(rows) == 1
    assert rows[0].identifiers[0].value.startswith("10.1007")
