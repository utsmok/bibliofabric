"""The items: find one behind a handle, list its bundles and files."""

import httpx
import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.dspace import DspaceClient, DspaceItem

from ..conftest import API, BASE_URL, PID_FIND, load_json

ITEM = load_json("item.json")
UUID = ITEM["uuid"]
HANDLE = ITEM["handle"]
ITEM_URL = f"{API}/core/items/{UUID}"
BUNDLES = load_json("bundles.json")
BUNDLE_URL = BUNDLES["_embedded"]["bundles"][0]["_links"]["bitstreams"]["href"]
PAGE = load_json("bitstreams_page.json")


def requests(httpx_mock):
    return httpx_mock.get_requests()


async def test_find_follows_the_redirect_of_pid_find(client, httpx_mock):
    httpx_mock.add_response(
        status_code=302, headers={"Location": ITEM_URL}, url=PID_FIND
    )
    httpx_mock.add_response(json=ITEM, url=ITEM_URL)

    item = await client.items.find(f"https://hdl.handle.net/{HANDLE}")

    assert isinstance(item, DspaceItem)
    assert item.uuid == UUID
    assert item.handle == HANDLE
    assert item.type == "item"
    assert item.last_modified.year == 2026
    assert item.values("dc.title") == [ITEM["name"]]
    assert item.bundles_url == f"{ITEM_URL}/bundles"
    first, second = requests(httpx_mock)
    assert dict(first.url.params) == {"id": f"hdl:{HANDLE}"}
    assert second.url == ITEM_URL


@pytest.mark.parametrize(
    "value",
    [
        "1721.1/179826",
        "hdl:1721.1/179826",
        "https://hdl.handle.net/1721.1/179826",
        f"{BASE_URL}/handle/1721.1/179826",
        "https://nrs.harvard.edu/urn-3:HUL.InstRepos:10976353",
    ],
)
async def test_find_sends_the_handle_spellings_as_hdl(client, httpx_mock, value):
    expected = "hdl:1/10976353" if "nrs.harvard" in value else "hdl:1721.1/179826"
    httpx_mock.add_response(
        status_code=302, headers={"Location": ITEM_URL}, url=PID_FIND
    )
    httpx_mock.add_response(json=ITEM, url=ITEM_URL)

    await client.items.find(value)

    assert dict(requests(httpx_mock)[0].url.params) == {"id": expected}


async def test_find_sends_a_doi_as_the_bare_doi(client, httpx_mock):
    httpx_mock.add_response(
        status_code=302, headers={"Location": ITEM_URL}, url=PID_FIND
    )
    httpx_mock.add_response(json=ITEM, url=ITEM_URL)

    await client.items.find("https://doi.org/10.1038/nplants.2016.145")

    assert dict(requests(httpx_mock)[0].url.params) == {
        "id": "10.1038/nplants.2016.145"
    }


async def test_find_takes_the_body_when_no_redirect_comes(client, httpx_mock):
    httpx_mock.add_response(json=ITEM, url=PID_FIND)
    item = await client.items.find(HANDLE)
    assert item.uuid == UUID
    assert len(requests(httpx_mock)) == 1


async def test_find_of_an_unknown_handle_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, url=PID_FIND)
    with pytest.raises(NotFoundError):
        await client.items.find("hdl:1721.1/000000000")
    assert len(requests(httpx_mock)) == 1


async def test_find_refuses_a_value_that_is_no_handle_or_doi(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="neither a DSpace handle nor a DOI"):
        await client.items.find(UUID)
    assert not requests(httpx_mock)


async def test_bundles_walks_every_page(client, httpx_mock):
    first = {
        "_embedded": {"bundles": BUNDLES["_embedded"]["bundles"][:2]},
        "_links": {
            "next": {"href": f"{ITEM_URL}/bundles?page=1&size=2"},
            "self": {"href": f"{ITEM_URL}/bundles"},
        },
        "page": {"number": 0, "size": 2, "totalPages": 3, "totalElements": 5},
    }
    second = {
        "_embedded": {"bundles": BUNDLES["_embedded"]["bundles"][2:4]},
        "_links": {
            "next": {"href": f"{ITEM_URL}/bundles?page=2&size=2"},
            "prev": {"href": f"{ITEM_URL}/bundles?page=0&size=2"},
        },
        "page": {"number": 1, "size": 2, "totalPages": 3, "totalElements": 5},
    }
    third = {
        "_embedded": {"bundles": BUNDLES["_embedded"]["bundles"][4:]},
        "_links": {"first": {"href": f"{ITEM_URL}/bundles"}},
        "page": {"number": 2, "size": 2, "totalPages": 3, "totalElements": 5},
    }
    httpx_mock.add_response(json=first, url=f"{ITEM_URL}/bundles")
    httpx_mock.add_response(json=second, url=f"{ITEM_URL}/bundles?page=1&size=2")
    httpx_mock.add_response(json=third, url=f"{ITEM_URL}/bundles?page=2&size=2")

    bundles = await client.items.bundles(UUID)

    assert [bundle.name for bundle in bundles] == [
        "ORIGINAL",
        "LICENSE",
        "CITED_DOCUMENT",
        "TEXT",
        "THUMBNAIL",
    ]
    assert bundles[0].bitstreams_url == BUNDLE_URL
    assert [request.url.path for request in requests(httpx_mock)] == [
        f"/server/api/core/items/{UUID}/bundles"
    ] * 3
    assert [request.url.params.get("page") for request in requests(httpx_mock)] == [
        None,
        "1",
        "2",
    ]


async def test_files_lists_the_original_bundle(client, httpx_mock):
    httpx_mock.add_response(json=BUNDLES, url=f"{ITEM_URL}/bundles")
    httpx_mock.add_response(json=PAGE, url=BUNDLE_URL)

    files = await client.items.files(UUID)

    assert [(file.name, file.size_bytes) for file in files] == [
        ("1-s2.0-S1556086425029375-main.pdf", 20698470),
        ("Corrigendum.pdf", 157621),
    ]
    corrigendum = files[1]
    assert corrigendum.bundle_name == "ORIGINAL"
    assert corrigendum.checksum is not None
    assert corrigendum.checksum.algorithm == "MD5"
    assert corrigendum.checksum.value == "b7b367dcc465306c74412677a7d6c255"
    assert corrigendum.content_url.endswith(f"/bitstreams/{corrigendum.uuid}/content")
    assert [request.url for request in requests(httpx_mock)] == [
        httpx.URL(f"{ITEM_URL}/bundles"),
        httpx.URL(BUNDLE_URL),
    ]


async def test_files_names_another_bundle(client, httpx_mock):
    text_url = next(
        bundle for bundle in BUNDLES["_embedded"]["bundles"] if bundle["name"] == "TEXT"
    )["_links"]["bitstreams"]["href"]
    httpx_mock.add_response(json=BUNDLES, url=f"{ITEM_URL}/bundles")
    httpx_mock.add_response(
        json={
            "_embedded": {"bitstreams": PAGE["_embedded"]["bitstreams"][:1]},
            "page": {},
        },
        url=text_url,
    )

    files = await client.items.files(UUID, bundle="TEXT")

    assert [file.name for file in files] == ["1-s2.0-S1556086425029375-main.pdf"]
    assert requests(httpx_mock)[-1].url.path == httpx.URL(text_url).path


async def test_files_of_a_missing_bundle_is_empty_without_a_listing(client, httpx_mock):
    httpx_mock.add_response(json=BUNDLES, url=f"{ITEM_URL}/bundles")
    assert await client.items.files(UUID, bundle="NO_SUCH_BUNDLE") == []
    assert len(requests(httpx_mock)) == 1


async def test_a_listing_that_is_no_object_raises_validation_error(client, httpx_mock):
    httpx_mock.add_response(json=[], url=f"{ITEM_URL}/bundles")
    with pytest.raises(Exception, match="_HalPage"):
        await client.items.bundles(UUID)


async def test_bundles_and_files_accept_the_item_model(client, httpx_mock):

    # bundles() once on its own, once inside files().
    httpx_mock.add_response(json=BUNDLES, url=f"{ITEM_URL}/bundles", is_reusable=True)
    httpx_mock.add_response(json=PAGE, url=BUNDLE_URL)
    item = DspaceItem.model_validate(ITEM)
    assert [bundle.name for bundle in await client.items.bundles(item)] == [
        "ORIGINAL",
        "LICENSE",
        "CITED_DOCUMENT",
        "TEXT",
        "THUMBNAIL",
    ]
    assert len(await client.items.files(item)) == 2
    with pytest.raises(ConfigurationError, match="carries no uuid"):
        await client.items.files(DspaceItem.model_validate({}))


async def test_items_percent_encode_traversal_and_query_injection(settings):
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(404)

    payload = "../collections?test=1#"
    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as hc,
        DspaceClient(settings=settings, http_client=hc) as dspace,
    ):
        with pytest.raises(NotFoundError):
            await dspace.items.get(payload)
        with pytest.raises(NotFoundError):
            await dspace.items.bundles(payload)

    assert [req.url.raw_path for req in captured] == [
        b"/server/api/core/items/..%2Fcollections%3Ftest%3D1%23",
        b"/server/api/core/items/..%2Fcollections%3Ftest%3D1%23/bundles",
    ]
    assert all(req.url.query == b"" for req in captured)


async def test_items_reject_empty_and_dot_segment_uuids(client):
    for bad_uuid in ("", "   ", ".", ".."):
        with pytest.raises(ConfigurationError):
            await client.items.get(bad_uuid)
        with pytest.raises(ConfigurationError):
            await client.items.bundles(bad_uuid)
    with pytest.raises(ConfigurationError, match="carries no uuid"):
        await client.items.bundles(DspaceItem.model_validate({}))
