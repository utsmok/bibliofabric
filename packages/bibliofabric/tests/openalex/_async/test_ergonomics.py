"""Ergonomics features: the locations and links resources, works rerank,
and works.oa_pdf_urls."""

import json

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.openalex import Link, LocationRecord

from ..conftest import envelope, load_fixture

LOCATION = load_fixture("location.json")
LINKS_PAGE = load_fixture("links_page.json")
RERANK_PAGE = load_fixture("work_search_rerank.json")
WORK_MULTI_OA = load_fixture("work_multi_oa.json")


def last_params(httpx_mock) -> dict[str, str]:
    return dict(httpx_mock.get_requests()[-1].url.params)


# --- /locations -------------------------------------------------------


async def test_locations_get_by_namespaced_id(client, httpx_mock):
    httpx_mock.add_response(json=LOCATION)
    record = await client.locations.get("doi:10.7717/peerj.4375")
    assert httpx_mock.get_requests()[-1].url.path == (
        "/locations/doi:10.7717/peerj.4375"
    )
    assert isinstance(record, LocationRecord)
    assert record.id == LOCATION["id"]
    assert record.work_id == LOCATION["work_id"]
    assert record.native_id_namespace == "doi"
    assert record.source_name == "PeerJ"
    assert record.is_retracted is False
    assert record.urls[0].url == LOCATION["urls"][0]["url"]
    assert record.urls[0].content_type == "html"
    assert record.ids[0].namespace == "eissn"


async def test_locations_search_shape_and_parse(client, httpx_mock):
    httpx_mock.add_response(json=envelope([LOCATION], count=1))
    page = await client.locations.search({"doi": "10.7717/peerj.4375"})
    params = last_params(httpx_mock)
    assert params["filter"] == "doi:10.7717/peerj.4375"
    assert params["per_page"] == "25"
    assert page.total == 1
    assert page.results[0].id == LOCATION["id"]


async def test_locations_batch_get_uses_id_and_doi_filters(client, httpx_mock):
    httpx_mock.add_response(json=envelope([LOCATION], count=1))
    by_id = await client.locations.batch_get(["doi:10.7717/peerj.4375"])
    assert last_params(httpx_mock)["filter"] == "id:doi:10.7717/peerj.4375"
    assert "doi:10.7717/peerj.4375" in by_id

    httpx_mock.add_response(json=envelope([LOCATION], count=1))
    by_doi = await client.locations.batch_get(["10.7717/peerj.4375"], field="doi")
    assert last_params(httpx_mock)["filter"] == "doi:10.7717/peerj.4375"
    assert "10.7717/peerj.4375" in by_doi


# --- /links -----------------------------------------------------------
async def test_links_origin_sends_filter_and_parses(client, httpx_mock):
    httpx_mock.add_response(json=LINKS_PAGE)
    edges = await client.links.origin("https://openalex.org/W2741809807")
    assert last_params(httpx_mock)["filter"] == "origin:W2741809807"
    assert len(edges) == len(LINKS_PAGE["results"])
    assert all(isinstance(edge, Link) for edge in edges)
    assert edges[0].target == LINKS_PAGE["results"][0]["target"]
    assert edges[0].link_type == "https://openalex.org/link-types/citation"
    # rows that only carry the pre-2026-12-07 `relationship` field parse
    # and normalize to the canonical /link-types/ form too
    assert edges[1].link_type == "https://openalex.org/link-types/citation"


async def test_links_origin_link_type_param_shortens_urls(client, httpx_mock):
    httpx_mock.add_response(json=LINKS_PAGE)
    httpx_mock.add_response(json=LINKS_PAGE)
    await client.links.origin("W2741809807", link_type="citation")
    assert last_params(httpx_mock)["filter"] == "origin:W2741809807,link_type:citation"
    await client.links.target(
        "W2741809807", link_type="https://openalex.org/link-types/subwork"
    )
    assert last_params(httpx_mock)["filter"] == "target:W2741809807,link_type:subwork"


async def test_links_target_sends_target_filter(client, httpx_mock):
    httpx_mock.add_response(json=envelope([LINKS_PAGE["results"][0]], count=1))
    edges = await client.links.target("W2741809807", limit=5)
    assert last_params(httpx_mock)["filter"] == "target:W2741809807"
    assert edges[0].origin == LINKS_PAGE["results"][0]["origin"]


# --- /links guards: the route only answers work-scoped list reads ------
async def _drain(edges):
    """Consume an async iterator so one ``await`` drives every case."""
    async for _edge in edges:
        pass


@pytest.mark.parametrize(
    ("call", "match"),
    [
        pytest.param(
            lambda links: links.get("L1"),
            "links\\.(origin|target)\\(\\)",
            id="get",
        ),
        pytest.param(
            lambda links: links.exists("L1"),
            "links\\.(origin|target)\\(\\)",
            id="exists",
        ),
        pytest.param(
            lambda links: links.batch_get(["L1"]),
            "links\\.(origin|target)\\(\\)",
            id="batch_get",
        ),
        pytest.param(
            lambda links: links.group_by("link_type"),
            "does not support (iterate_)?group_by",
            id="group_by",
        ),
        pytest.param(
            lambda links: _drain(links.iterate_group_by("link_type")),
            "does not support (iterate_)?group_by",
            id="iterate_group_by",
        ),
        pytest.param(
            lambda links: links.sample(10),
            "does not support sample",
            id="sample",
        ),
    ],
)
async def test_links_unsupported_operations_raise_without_request(
    client, httpx_mock, call, match
):
    with pytest.raises(ConfigurationError, match=match):
        await call(client.links)
    assert httpx_mock.get_requests() == []


async def test_links_list_reads_require_origin_or_target(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="origin or target filter"):
        await client.links.search()
    with pytest.raises(ConfigurationError, match="origin or target filter"):
        await client.links.count()
    with pytest.raises(ConfigurationError, match="origin or target filter"):
        await client.links.first()
    with pytest.raises(ConfigurationError, match="origin or target filter"):
        [edge async for edge in client.links.iterate()]
    assert httpx_mock.get_requests() == []


async def test_links_list_reads_pass_with_origin_filter(client, httpx_mock):
    httpx_mock.add_response(json=envelope([LINKS_PAGE["results"][0]], count=1))
    page = await client.links.search({"origin": "W2741809807"})
    assert last_params(httpx_mock)["filter"] == "origin:W2741809807"
    assert page.results[0].origin == LINKS_PAGE["results"][0]["origin"]


# --- rerank -----------------------------------------------------------


async def test_search_rerank_param_and_meta_flag(client, httpx_mock):
    httpx_mock.add_response(json=RERANK_PAGE)
    page = await client.works.search(query="open peer review", rerank=True)
    assert last_params(httpx_mock)["rerank"] == "true"
    assert page.meta["reranked"] is True
    assert page.results[0].id == RERANK_PAGE["results"][0]["id"]
    assert page.total == RERANK_PAGE["meta"]["count"]


async def test_search_omits_rerank_by_default(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.works.search(query="open peer review")
    assert "rerank" not in last_params(httpx_mock)


# --- oa_pdf_urls ------------------------------------------------------


async def test_oa_pdf_urls_best_oa_first_and_deduped(client, httpx_mock):
    httpx_mock.add_response(json=WORK_MULTI_OA)
    urls = await client.works.oa_pdf_urls("10.48550/arXiv.1706.03762")
    # works.get() sends DOI singletons with the doi: prefix (free $0 route).
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/works/doi:10.48550/arxiv.1706.03762"
    assert request.url.raw_path.startswith(b"/works/doi%3A10.48550%2Farxiv.1706.03762")
    best = WORK_MULTI_OA["best_oa_location"]["pdf_url"]
    second = "https://langtaosha.org.cn/index.php/lts/preprint/download/10/108"
    # The arXiv copies rank equal (open access, submitted, repository), so
    # the tie order applies: best_oa_location, primary_location, locations.
    # The duplicate URL keeps its first position; the copy with no source
    # host ranks after every repository copy.
    assert urls == [best, second]


async def test_oa_pdf_urls_skips_null_pdfs(client, httpx_mock):
    work = load_fixture("work.json")
    httpx_mock.add_response(json=work)
    urls = await client.works.oa_pdf_urls(work["id"])
    assert urls == [loc["pdf_url"] for loc in work["locations"] if loc.get("pdf_url")]


async def test_oa_pdf_urls_empty_when_no_pdf(client, httpx_mock):
    payload = json.loads(json.dumps(WORK_MULTI_OA))
    for loc in [
        payload["best_oa_location"],
        payload["primary_location"],
        *payload["locations"],
    ]:
        loc["pdf_url"] = None
    httpx_mock.add_response(json=payload)
    assert await client.works.oa_pdf_urls(payload["id"]) == []


def pdf_location(
    pdf_url: str,
    *,
    is_oa: bool | None = True,
    version: str | None = "publishedVersion",
    source_type: str | None = "repository",
) -> dict:
    """Build one location that carries a PDF, for the ranking tests."""
    return {
        "is_oa": is_oa,
        "version": version,
        "pdf_url": pdf_url,
        "source": None if source_type is None else {"type": source_type},
    }


async def test_oa_pdf_urls_ranks_open_published_repository_first(client, httpx_mock):
    httpx_mock.add_response(
        json={
            "id": "https://openalex.org/W1",
            "locations": [
                pdf_location(
                    "https://publisher.example/closed.pdf",
                    is_oa=False,
                    source_type="journal",
                ),
                pdf_location(
                    "https://repo.example/accepted.pdf", version="acceptedVersion"
                ),
                pdf_location("https://publisher.example/oa.pdf", source_type="journal"),
                pdf_location("https://repo.example/published.pdf"),
                pdf_location(
                    "https://repo.example/submitted.pdf", version="submittedVersion"
                ),
                pdf_location(
                    "https://repo.example/unknown.pdf",
                    is_oa=None,
                    version="acceptedVersion",
                ),
            ],
        }
    )
    urls = await client.works.oa_pdf_urls("W1")
    assert urls == [
        "https://repo.example/published.pdf",
        "https://publisher.example/oa.pdf",
        "https://repo.example/accepted.pdf",
        "https://repo.example/submitted.pdf",
        "https://publisher.example/closed.pdf",
        "https://repo.example/unknown.pdf",
    ]


async def test_oa_pdf_urls_keeps_api_order_between_equal_copies(client, httpx_mock):
    httpx_mock.add_response(
        json={
            "id": "https://openalex.org/W1",
            "best_oa_location": pdf_location("https://best.example/a.pdf"),
            "primary_location": pdf_location("https://primary.example/b.pdf"),
            "locations": [
                pdf_location("https://first.example/c.pdf"),
                pdf_location("https://second.example/d.pdf"),
            ],
        }
    )
    urls = await client.works.oa_pdf_urls("W1")
    assert urls == [
        "https://best.example/a.pdf",
        "https://primary.example/b.pdf",
        "https://first.example/c.pdf",
        "https://second.example/d.pdf",
    ]
