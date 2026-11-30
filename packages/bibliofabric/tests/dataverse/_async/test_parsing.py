"""Model parsing against trimmed real payloads."""

import pytest

from bibliofabric import ValidationError

from ..conftest import (
    DATASET_PID,
    citation_block,
    dataset,
    envelope,
    field,
    file_entry,
    load_fixture,
    search_envelope,
    search_item,
    version,
)


async def test_dataset_parses_with_persistent_id_property(client, httpx_mock):
    httpx_mock.add_response(json=dataset())
    got = await client.datasets.get(46625)
    assert got.persistent_id == DATASET_PID
    assert got.latest_version.version == "1.0"
    assert got.latest_version.license.name == "CC0 1.0"


async def test_version_keeps_typed_field_values(client, httpx_mock):
    httpx_mock.add_response(json=envelope(version()))
    got = await client.datasets.version(DATASET_PID)
    block = got.metadata_blocks["citation"]
    title = next(f for f in block.fields if f.type_name == "title")
    author = next(f for f in block.fields if f.type_name == "author")
    assert title.value == "A dataset"
    assert author.multiple is True
    assert author.value[0]["authorName"]["value"] == "Finch, Fiona"


async def test_file_entry_parses_nested_datafile(client, httpx_mock):
    httpx_mock.add_response(json=envelope(file_entry()))
    got = await client.files.get(2498426)
    assert got.file_id == 2498426
    assert got.filename == "lat_am_rep_materials.zip"
    assert got.data_file.checksum.type == "MD5"
    assert got.data_file.filesize == 2545568


async def test_search_items_parse_all_three_types(client, httpx_mock):
    items = [search_item("dataset"), search_item("file"), search_item("dataverse")]
    httpx_mock.add_response(json=search_envelope(items, facets=[]))
    page = await client.search.search(query="*")
    assert len(page.results) == 3
    assert page.results[1].file_id == 2498426
    assert page.results[2].parent_dataverse_identifier == "harvard"
    assert page.meta["total_count"] == 3


async def test_content_items_parse_datasets_and_collections(client, httpx_mock):
    payload = load_fixture("dataverse_small_contents.json")
    payload["data"].append(
        {
            "id": 1,
            "type": "dataverse",
            "alias": "sub-lab",
            "name": "Sub Lab",
            "isMetadataBlockFound": False,
        }
    )
    httpx_mock.add_response(json=payload)
    contents = await client.dataverses.contents("SEE_Precursors")
    kinds = {item.is_dataset for item in contents}
    assert kinds == {True, False}
    assert contents[-1].alias == "sub-lab"


async def test_metric_response_parses_count_and_series(client, httpx_mock):
    httpx_mock.add_response(json=envelope({"count": 120635}))
    httpx_mock.add_response(json=envelope([{"date": "2007-11", "count": 573}]))
    got = await client.metrics.get("datasets")
    assert got.count == 120635
    series = await client.metrics.get("downloads", monthly=True)
    assert series.count is None
    assert series.data[0]["count"] == 573


async def test_foreign_shape_raises_validation_error(client, httpx_mock):
    httpx_mock.add_response(json=envelope({"nothing": "matches"}))
    with pytest.raises(ValidationError):
        await client.files.get(2498426)


async def test_unknown_fields_survive_through_extra_allow(client, httpx_mock):
    httpx_mock.add_response(json=envelope(version(someFutureField={"x": 1})))
    got = await client.datasets.version(DATASET_PID)
    assert got.model_extra["someFutureField"] == {"x": 1}


def test_field_builder_shapes_match_the_wire():
    compound = field("author", [{"a": 1}], multiple=True, type_class="compound")
    assert compound == {
        "typeName": "author",
        "multiple": True,
        "typeClass": "compound",
        "value": [{"a": 1}],
    }


def test_citation_block_carries_three_fields():
    assert len(citation_block()["fields"]) == 3
