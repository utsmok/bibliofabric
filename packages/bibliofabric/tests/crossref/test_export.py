"""Export adapter: the Crossref work fixture maps onto an export record."""

import json
from pathlib import Path

from bibliofabric.crossref import Work  # importing the client registers its adapter
from bibliofabric.export import as_record

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "work_get.json"
PAYLOAD = json.loads(FIXTURE.read_text())["message"]
RECORD = as_record(Work.model_validate(PAYLOAD))


def test_core_bibliographic_fields() -> None:
    assert RECORD.title == "Nanometre-scale thermometry in a living cell"
    assert RECORD.type == "article"
    assert RECORD.year == 2013
    assert RECORD.doi == "10.1038/nature12373"
    assert RECORD.url == "https://doi.org/10.1038/nature12373"
    assert RECORD.source == "crossref"
    assert RECORD.source_id == "10.1038/nature12373"


def test_venue_biblio_publisher_and_identifiers() -> None:
    assert RECORD.venue == "Nature"
    assert RECORD.venue_abbreviation == "Nature"
    assert RECORD.volume == "500"
    assert RECORD.issue == "7460"
    assert RECORD.first_page == "54"
    assert RECORD.last_page == "58"
    assert RECORD.publisher == "Springer Science and Business Media LLC"
    assert RECORD.issns == ("0028-0836", "1476-4687")
    assert RECORD.cited_by_count == 1870


def test_authors_keep_family_given_split() -> None:
    first = RECORD.authors[0]
    assert first.family == "Kucsko"
    assert first.given == "G."
    assert first.name == "G. Kucsko"


def test_references_keep_only_entries_with_a_doi() -> None:
    assert "10.1038/nature03509" in RECORD.references
    assert all(reference.startswith("10.") for reference in RECORD.references)


def test_missing_fields_stay_none() -> None:
    assert RECORD.abstract is None
    assert RECORD.isbns == ()
