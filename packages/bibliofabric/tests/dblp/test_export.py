"""The DBLP publication adapters against a real record page and search hit."""

from bibliofabric.dblp import Publication, PublicationRecord, parse_record
from bibliofabric.export.record import as_record

from .conftest import RECORD_XML


def test_record_page_maps_the_export_record():
    work = PublicationRecord.model_validate(parse_record(RECORD_XML))
    record = as_record(work)
    assert record.title and record.title.startswith("GenDiS3 database")
    assert record.type == "article"
    assert record.year == 2025
    assert record.doi == "10.1093/database/baaf035"
    assert record.venue == "Database J. Biol. Databases Curation"
    assert record.authors[0].name == "Sarthak Joshi"
    assert record.authors[0].orcid == "0009-0006-0263-5829"
    assert record.source == "dblp"
    assert record.source_id == "journals/biodb/JoshiMKJIS25"


def test_search_hit_maps_the_export_record():
    work = Publication.model_validate(
        {
            "authors": {"author": [{"@pid": "12/5363", "text": "Adwait Joshi"}]},
            "title": "A publication.",
            "venue": "SIGMOD",
            "year": "2024",
            "type": "Conference Paper",
            "key": "conf/sigmod/X24",
            "doi": "10.1145/1",
            "url": "https://dblp.org/rec/conf/sigmod/X24.html",
            "pages": "1-10",
        }
    )
    record = as_record(work)
    assert record.title == "A publication."
    assert record.type == "conference-paper"
    assert record.year == 2024
    assert record.venue == "SIGMOD"
    assert record.doi == "10.1145/1"
    assert record.first_page == "1"
    assert record.last_page == "10"
    assert record.source_id == "conf/sigmod/X24"
