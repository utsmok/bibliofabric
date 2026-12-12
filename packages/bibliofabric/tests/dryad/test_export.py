"""The Dryad dataset and version adapters against real payloads."""

from bibliofabric.dryad import DryadDataset, DryadVersion
from bibliofabric.export.record import as_record

from .conftest import load_fixture


def test_dataset_maps_the_export_record():
    work = DryadDataset.model_validate(load_fixture("dataset.json"))
    record = as_record(work)
    assert record.title and record.title.startswith("Distinct predatory behaviors")
    assert record.type == "dataset"
    assert record.year == 2021
    assert record.doi == "10.5061/dryad.7rh4625"
    assert len(record.authors) == 4
    assert record.source == "dryad"
    assert record.source_id == "10.5061/dryad.7rh4625"


def test_version_maps_the_export_record():
    work = DryadVersion.model_validate(load_fixture("version.json"))
    record = as_record(work)
    assert record.title
    assert record.type == "dataset"
    assert record.year == 2019
    assert record.source == "dryad"
