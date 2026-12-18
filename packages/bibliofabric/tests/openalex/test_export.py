"""Export adapter: the OpenAlex Work fixture maps onto an export record."""

import json
from pathlib import Path

from bibliofabric.export import as_record, as_venue
from bibliofabric.openalex import Source, Work  # importing registers the adapters

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "work.json"
RECORD = as_record(Work.model_validate(json.loads(FIXTURE.read_text())))


def test_core_bibliographic_fields() -> None:
    assert str(RECORD.title).startswith("The state of OA:")
    assert RECORD.type == "article"
    assert RECORD.year == 2018
    assert RECORD.date == "2018-02-13"
    assert RECORD.doi == "10.7717/peerj.4375"
    assert RECORD.pmid == "29456894"
    assert RECORD.source == "openalex"
    assert RECORD.source_id == "W2741809807"


def test_venue_biblio_and_publisher_come_from_the_primary_location() -> None:
    assert RECORD.venue == "PeerJ"
    assert RECORD.publisher == "PeerJ, Inc."
    assert RECORD.issns == ("2167-8359",)
    assert RECORD.volume == "6"
    assert RECORD.first_page == "e4375"


def test_abstract_is_rebuilt_from_the_inverted_index() -> None:
    assert RECORD.abstract is not None
    assert RECORD.abstract.startswith("Despite growing interest in Open Access (OA)")


def test_authors_orcids_and_affiliations() -> None:
    first = RECORD.authors[0]
    assert first.name == "Heather Piwowar"
    assert first.orcid == "0000-0003-1613-5981"
    assert first.affiliations == ("Impactstory, Sanford, NC, USA",)


def test_references_keep_bare_openalex_ids() -> None:
    assert RECORD.references[0] == "W1560783210"
    assert RECORD.cited_by_count == 1729


def test_keywords_language_license_and_funders() -> None:
    assert "open access" in RECORD.keywords
    assert RECORD.language == "en"
    assert RECORD.license is None or "cc-by" in str(RECORD.license)


def test_source_maps_to_a_venue_record() -> None:
    source = Source(
        display_name="PeerJ",
        issn=["2167-8359"],
        issn_l="2167-8359",
        host_organization_name="PeerJ Media",
        homepage_url="https://peerj.com",
    )
    venue = as_venue(source)
    assert venue.title == "PeerJ"
    assert venue.issn_l == "2167-8359"
    assert venue.issns == ("2167-8359",)
    assert venue.publisher == "PeerJ Media"
    assert venue.url == "https://peerj.com"
