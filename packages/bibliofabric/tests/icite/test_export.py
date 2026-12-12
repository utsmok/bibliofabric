"""Export adapter mapping from iCite publications."""

from bibliofabric.export.record import ExportRecord, as_record
from bibliofabric.icite import Publication

from .conftest import load_fixture

PUBLICATION = load_fixture("publication.json")
BATCH = load_fixture("pubs_batch.json")


def as_export(record: dict) -> ExportRecord:
    return as_record(Publication.model_validate(record))


def test_maps_the_full_record():
    record = as_export(PUBLICATION)
    assert record.source == "icite"
    assert record.source_id == "22897185"
    assert record.pmid == "22897185"
    assert record.title == PUBLICATION["title"]
    assert record.type == "article"
    assert record.year == 2012
    assert record.venue == "Int Nurs Rev"
    assert record.doi == "10.1111/j.1466-7657.2012.00998.x"
    assert record.cited_by_count == PUBLICATION["citation_count"]
    assert record.references == tuple(str(r) for r in PUBLICATION["references"][:3])
    assert (
        record.extra["relative_citation_ratio"]
        == PUBLICATION["relative_citation_ratio"]
    )
    assert record.extra["apt"] == PUBLICATION["apt"]


def test_maps_author_name_parts():
    record = as_export(PUBLICATION)
    first = record.authors[0]
    assert first.name == "Wu, C-J Jo"
    assert first.family == "Wu"
    assert first.given == "C-J Jo"


def test_maps_a_record_without_authors_or_metrics():
    record = as_export(BATCH["data"][1])
    assert record.authors == ()
    assert record.type in {"article", "other"}


def test_lowercases_the_doi():
    record = as_export({**PUBLICATION, "doi": "10.1234/ABC.X"})
    assert record.doi == "10.1234/abc.x"


def test_hand_record_round_trips_through_the_dispatch():
    assert as_record(ExportRecord(title="built by hand")) is not None
