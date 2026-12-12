"""Model parsing against trimmed real records."""

from bibliofabric.icite import Publication

from .conftest import load_fixture

PUBLICATION = load_fixture("publication.json")
BATCH = load_fixture("pubs_batch.json")


def test_parses_the_single_record_fixture():
    record = Publication.model_validate(PUBLICATION)
    assert record.pmid == 22897185
    assert record.title == PUBLICATION["title"]
    assert record.doi == "10.1111/j.1466-7657.2012.00998.x"
    assert record.authors[0].lastName == "Wu"
    assert record.citation_count == PUBLICATION["citation_count"]
    assert record.references == PUBLICATION["references"][:3]
    year, cited = next(iter(record.citedByPmidsByYear[0].items()))
    assert isinstance(year, str) and isinstance(cited, int)


def test_keeps_unknown_fields():
    record = Publication.model_validate(PUBLICATION)
    assert record.model_extra is not None
    assert record.model_extra["_extra_unknown_key"] == "kept"


def test_parses_records_without_authors():
    record = Publication.model_validate(BATCH["data"][1])
    assert record.authors == []
    assert record.title  # the record is otherwise a real publication


def test_parses_collective_authors():
    record = Publication.model_validate(BATCH["data"][2])
    collective = [author for author in record.authors if author.firstName is None]
    assert collective
    assert all(author.fullName for author in collective)


def test_null_metrics_stay_none():
    record = Publication.model_validate(
        {**PUBLICATION, "relative_citation_ratio": None, "apt": None}
    )
    assert record.relative_citation_ratio is None
    assert record.apt is None
