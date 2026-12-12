"""The Dataverse dataset and search-hit adapters against real payloads."""

from bibliofabric.dataverse import Dataset, SearchResult
from bibliofabric.export.record import as_record

from .conftest import dataset, search_item


def test_dataset_maps_the_export_record():
    work = Dataset.model_validate(dataset()["data"])
    record = as_record(work)
    assert record.title == "A dataset"
    assert record.type == "dataset"
    assert record.authors[0].name == "Finch, Fiona"
    assert record.doi
    assert record.license == "CC0 1.0"
    assert record.source == "dataverse"


def test_search_hit_maps_the_export_record():
    work = SearchResult.model_validate(search_item("dataset"))
    record = as_record(work)
    assert record.title
    assert record.type == "dataset"
    assert record.source == "dataverse"
