"""Models, query builders, and the record parser; no I/O, runs once."""

import pytest

from bibliofabric.dblp import (
    Author,
    AuthorRef,
    Completion,
    Publication,
    PublicationRecord,
    Venue,
    parse_record,
    record_key,
)
from bibliofabric.dblp.unwrapper import DblpUnwrapper
from bibliofabric.exceptions import APIError, ConfigurationError, ValidationError

from .conftest import RECORD_XML


def test_publication_maps_the_info_object():
    publication = Publication.model_validate(
        {
            "authors": {"author": [{"@pid": "12/5363", "text": "Adwait Joshi"}]},
            "title": "A publication.",
            "venue": "SIGMOD",
            "year": "2024",
            "type": "Conference Paper",
            "access": "open",
            "key": "conf/sigmod/X24",
            "doi": "10.1145/1",
            "ee": "https://doi.org/10.1145/1",
            "url": "https://dblp.org/rec/conf/sigmod/X24.html",
            "pages": "1-10",
        }
    )
    assert publication.key == "conf/sigmod/X24"
    assert publication.title == "A publication."
    assert publication.venue == ["SIGMOD"]
    assert publication.year == 2024
    assert publication.authors[0].pid == "12/5363"
    assert publication.authors[0].name == "Adwait Joshi"
    assert publication.ee == ["https://doi.org/10.1145/1"]
    assert publication.pages == "1-10"


def test_publication_serves_venue_as_a_list_sometimes():
    publication = Publication.model_validate(
        {"venue": ["SIGMOD", "PODS"], "year": "2024"}
    )
    assert publication.venue == ["SIGMOD", "PODS"]


def test_publication_serves_one_author_as_an_object():
    publication = Publication.model_validate(
        {"authors": {"author": {"@pid": "1/2", "text": "One"}}, "year": "2024"}
    )
    assert [author.name for author in publication.authors] == ["One"]


def test_publication_without_authors_or_year():
    publication = Publication.model_validate({"key": "journals/x/Y"})
    assert publication.authors == []
    assert publication.venue == []
    assert publication.year in (0, None)


def test_author_maps_notes():
    author = Author.model_validate(
        {
            "author": "Gerhard Weikum",
            "url": "https://dblp.org/pid/w/GerhardWeikum",
            "notes": {
                "note": [
                    {"@type": "affiliation", "text": "MPI-INF"},
                    {"@type": "award", "text": "Zuse Medal"},
                ]
            },
        }
    )
    assert author.name == "Gerhard Weikum"
    assert author.pid == "w/GerhardWeikum"
    assert [note.type for note in author.notes] == ["affiliation", "award"]


def test_author_serves_one_note_as_an_object():
    author = Author.model_validate(
        {
            "author": "One",
            "url": "https://dblp.org/pid/x/One",
            "notes": {"note": {"@type": "affiliation", "text": "Uni"}},
        }
    )
    assert author.notes[0].text == "Uni"


def test_venue_maps_the_venue_name():
    venue = Venue.model_validate(
        {
            "venue": "ACM SIGMOD Conference (SIGMOD)",
            "acronym": "SIGMOD",
            "type": "Conference or Workshop",
            "url": "https://dblp.org/db/conf/sigmod/index.html",
        }
    )
    assert venue.name == "ACM SIGMOD Conference (SIGMOD)"
    assert venue.acronym == "SIGMOD"


def test_completion_maps_the_counts():
    completion = Completion.model_validate(
        {"@sc": "1", "@dc": "6", "@oc": "19", "@id": "81323", "text": "sigmod"}
    )
    assert completion.text == "sigmod"
    assert (completion.sc, completion.dc, completion.oc) == (1, 6, 19)


def test_author_ref_aliases():
    ref = AuthorRef.model_validate(
        {"text": "A. Author", "@pid": "1/2", "@orcid": "0000-0002"}
    )
    assert (ref.name, ref.pid, ref.orcid) == ("A. Author", "1/2", "0000-0002")


def test_record_key_accepts_the_spellings():
    assert record_key("journals/biodb/JoshiMKJIS25") == "journals/biodb/JoshiMKJIS25"
    assert record_key(" https://dblp.org/rec/journals/biodb/JoshiMKJIS25 ") == (
        "journals/biodb/JoshiMKJIS25"
    )
    assert record_key("https://dblp.org/rec/conf/sigmod/X24.xml") == "conf/sigmod/X24"
    assert record_key("https://dblp.org/rec/conf/sigmod/X24.html") == "conf/sigmod/X24"
    assert (
        record_key("https://api.dblp.org/v1/rec/journals/biodb/JoshiMKJIS25.xml")
        == "journals/biodb/JoshiMKJIS25"
    )


def test_record_key_rejects_a_blank_key():
    with pytest.raises(ConfigurationError, match="empty"):
        record_key("   ")


def test_parse_record_maps_the_xml_page():
    record = PublicationRecord.model_validate(parse_record(RECORD_XML))
    assert record.key == "journals/biodb/JoshiMKJIS25"
    assert record.pubtype == "article"
    assert record.mdate == "2025-10-14"
    assert record.authors[0].name == "Sarthak Joshi"
    assert record.authors[0].orcid == "0009-0006-0263-5829"
    assert record.authors[1].orcid is None
    assert record.year == 2025
    assert record.journal == "Database J. Biol. Databases Curation"
    assert record.ee == ["https://doi.org/10.1093/database/baaf035"]
    assert record.url == ["db/journals/biodb/biodb2025.html#JoshiMKJIS25"]
    assert record.stream == "streams/journals/biodb"


def test_parse_record_rejects_a_body_that_is_not_xml():
    with pytest.raises(ValidationError):
        parse_record("<html>404</html-not-xml")


def test_parse_record_rejects_an_empty_dblp_root():
    with pytest.raises(ValidationError, match="0 records"):
        parse_record("<dblp></dblp>")


def test_unwrapper_raises_for_dropped_or_malformed_hits():
    """A hit without an info object must raise, not shrink the answer."""
    unwrapper = DblpUnwrapper()
    with pytest.raises(APIError, match="no info object"):
        unwrapper.results(
            {"result": {"hits": {"hit": [{"info": {"title": "ok"}}, {"@id": "1"}]}}}
        )
    with pytest.raises(APIError, match="DBLP search answer"):
        unwrapper.results(["not", "an", "object"])
    with pytest.raises(APIError, match="hit entries belong"):
        unwrapper.results({"result": {"hits": {"hit": "junk"}}})
    assert unwrapper.results({"result": {"hits": {"@total": "0"}}}) == []
