"""Request shape and behavior of the referential resources (mocked)."""

import pytest

from bibliofabric import NotFoundError

from ..conftest import (
    author_record,
    domain_record,
    instance_record,
    journal_record,
    metadata_record,
    project_record,
    search_envelope,
    structure_record,
)


async def test_structures_get_by_docid(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([structure_record()]))
    structure = await client.structures.get("121353")
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/ref/structure"
    assert request.url.params["q"] == 'docid:"121353"'
    assert request.url.params["wt"] == "json"
    assert "acronym_s" in request.url.params["fl"]
    assert structure.name == "Division of Medicine"
    assert structure.parent_name == ["University College London [UCL]"]


async def test_structure_multivalued_parent_fields(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([structure_record()]))
    structure = await client.structures.get("121353")
    assert structure.parent_docid == [300875]


async def test_ref_get_miss_raises_not_found(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([], num_found=0))
    with pytest.raises(NotFoundError):
        await client.authors.get("000000-0")


async def test_authors_get_quotes_dashed_docids(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([author_record()]))
    author = await client.authors.get("164005-0")
    assert httpx_mock.get_requests()[0].url.params["q"] == 'docid:"164005-0"'
    assert author.full_name == "Carole Graff"


async def test_ref_exists(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([], num_found=1))
    httpx_mock.add_response(json=search_envelope([], num_found=0))
    assert await client.journals.exists("18452") is True
    assert await client.journals.exists("00000") is False


async def test_journals_search_maps_issn_lists(httpx_mock, client):
    httpx_mock.add_response(
        json=search_envelope([journal_record(issn_s=["1063-7818", "1063-7826"])])
    )
    page = await client.journals.search(query="text:quantum electronics", page_size=2)
    assert page.results[0].issn == ["1063-7818", "1063-7826"]


async def test_domains_and_metadata_and_projects(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([domain_record()]))
    httpx_mock.add_response(json=search_envelope([metadata_record()]))
    httpx_mock.add_response(json=search_envelope([project_record()]))
    domains = await client.domains.search(query="code_s:chim", page_size=1)
    metadata = await client.metadata.search(
        query="metaName_s:dumas_degreeSubject", page_size=1
    )
    projects = await client.anr_projects.search(query="acronym_s:PARURES", page_size=1)
    assert domains.results[0].code == "chim"
    assert metadata.results[0].meta_name == "dumas_degreeSubject"
    assert projects.results[0].reference == "ANR-06-BLAN-0273"


async def test_european_projects_use_their_path(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([project_record()]))
    await client.european_projects.search(query="*", page_size=1)
    assert httpx_mock.get_requests()[0].url.path == "/ref/europeanproject"


async def test_instances_page_by_offset_without_cursor(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([instance_record()], num_found=199))
    page = await client.instances.search(page_size=3, page=2)
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/ref/instance"
    assert request.url.params["start"] == "3"
    assert "cursorMark" not in request.url.params
    assert page.results[0].code == "tel"


async def test_instances_get_by_id(httpx_mock, client):
    httpx_mock.add_response(
        json=search_envelope(
            [
                instance_record(),
                instance_record("10", code="hal", name="HAL"),
            ],
            num_found=199,
        )
    )
    instance = await client.instances.get("10")
    # /ref/instance ignores q, so the client matches against the full table.
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/ref/instance"
    assert instance.code == "hal"


async def test_instances_get_miss_raises_not_found(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([instance_record()], num_found=199))
    # The walk fetches the next offset page before it gives up.
    httpx_mock.add_response(json=search_envelope([], num_found=199))
    with pytest.raises(NotFoundError):
        await client.instances.get("999")


async def test_instances_exists_reads_the_table(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([instance_record()], num_found=199))
    assert await client.instances.exists("9") is True
    httpx_mock.add_response(json=search_envelope([instance_record()], num_found=199))
    httpx_mock.add_response(json=search_envelope([], num_found=199))
    assert await client.instances.exists("999") is False


async def test_instances_batch_get_keys_by_id(httpx_mock, client):
    httpx_mock.add_response(
        json=search_envelope(
            [instance_record(), instance_record("10", code="hal", name="HAL")],
            num_found=199,
        )
    )
    got = await client.instances.batch_get(["10"])
    assert httpx_mock.get_requests()[0].url.params["q"] == 'id:("10")'
    assert sorted(got) == ["10"]


async def test_ref_batch_get_defaults_to_docid(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([structure_record()]))
    got = await client.structures.batch_get(["121353"])
    assert httpx_mock.get_requests()[0].url.params["q"] == 'docid:("121353")'
    assert sorted(got) == ["121353"]


async def test_deprecated_instance_flag_reads_as_bool(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([instance_record()]))
    instance = await client.instances.get("9")
    assert instance.deprecated is False
