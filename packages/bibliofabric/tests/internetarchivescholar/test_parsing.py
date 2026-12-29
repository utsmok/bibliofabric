"""Model parsing against trimmed live payloads (captured 2026-12-29)."""

from datetime import UTC, date, datetime

from bibliofabric.internetarchivescholar import (
    Container,
    Creator,
    File,
    FulltextCapture,
    Release,
)
from bibliofabric.internetarchivescholar.models import FileUrl, ReleaseRef

from .conftest import DOI, PMID, load_fixture

RELEASE = load_fixture("release.json")
DATACITE = load_fixture("release_datacite.json")
CROSSREF = load_fixture("release_crossref.json")
CONTAINER = load_fixture("container.json")
DOAJ = load_fixture("container_doaj.json")
CREATOR = load_fixture("creator.json")
FILE = load_fixture("file.json")


def test_a_journal_release_parses_with_its_parts():
    got = Release.model_validate(RELEASE)
    assert got.id == RELEASE["id"] and got.doi == DOI and got.pmid == PMID
    assert got.pmcid == "PMC1817752"
    assert got.extid("wikidata_qid") == "Q27826357" and got.extid("isbn13") is None
    assert got.release_date == date(2007, 3, 21) and got.release_year == 2007
    assert got.created == datetime(2025, 5, 23, 17, 30, 19, 120000, tzinfo=UTC)
    assert got.release_type == "article-journal" and got.release_stage == "published"
    assert got.license_slug == "CC-BY" and got.language == "en" and got.pages == "e308"
    assert got.abstracts == [] and got.citations == [] and got.publisher
    assert len(got.refs) == 37 and isinstance(got.refs[0], ReleaseRef)
    assert got.refs[0].key == "ref1" and got.refs[0].year == 1985
    assert got.refs[0].extra == {"authors": ["SE Fienberg"]}
    assert [c.raw_name for c in got.contribs][:2] == [
        "Heather A. Piwowar",
        "Roger S. Day",
    ]
    first = got.contribs[0]
    assert first.position == 0 and first.extra is not None
    assert first.extra == {"seq": "first"}
    assert got.extra is not None and got.extra["crossref"]["type"] == "journal-article"
    # An undocumented key lands in the model instead of rejecting the record.
    widened = Release.model_validate({**RELEASE, "new_key": 1})
    assert widened.model_extra == {"new_key": 1}


def test_a_datacite_release_parses_its_abstract_and_sparse_references():
    got = Release.model_validate(DATACITE)
    assert got.release_type == "dataset" and got.source is not None
    assert got.source.endswith("datacite") and got.release_year == 2026
    assert got.language == "en" and got.volume is None and got.container_id is None
    assert got.publisher == "National Institute for Fusion Science (NIFS)"
    assert len(got.abstracts) == 1 and got.abstracts[0].mimetype == "text/plain"
    content = got.abstracts[0].content
    assert content is not None and content.startswith("Reference points of wavelength")
    # A DataCite reference carries only a DOI link, in ``extra``.
    assert [ref.extra for ref in got.refs] == [
        {"doi": "https://doi.org/10.1585/pfr.10.1402056"},
        {"doi": "https://doi.org/10.1585/pfr.9.1402039"},
    ]
    assert got.refs[0].key is None and got.refs[1].index == 1
    first = got.contribs[0]
    assert first.raw_name == "Chihiro SUZUKI" and first.surname == "SUZUKI"
    assert first.extra == {"orcid": "0000-0001-6536-9034"}
    assert got.extra is not None
    assert got.extra["datacite"]["resourceTypeGeneral"] == "Dataset"
    assert got.extra["release_month"] == DATACITE["extra"]["release_month"]


def test_a_crossref_release_keeps_reference_links():
    got = Release.model_validate(CROSSREF)
    assert got.doi == "10.1038/nature12373" and got.volume == "500"
    assert got.issue == "7460" and got.release_year == 2013
    assert got.release_date is None and got.license_slug is None
    assert got.abstracts == []
    assert got.refs[0].key == "nature12373-b1" and got.refs[0].extra is None
    linked = got.refs[1]
    assert linked.extra == {
        "doi": "10.1038/nature03509",
        "volume": "434",
        "authors": ["Lucchetta E."],
    }
    assert got.extra is not None
    assert got.extra["crossref"]["alternative-id"] == ["BFnature12373"]


def test_containers_parse():
    got = Container.model_validate(CONTAINER)
    assert (
        got.name == "PLoS ONE" and got.issnl == "1932-6203" and got.issne == got.issnl
    )
    assert got.issnp is None and got.wikidata_qid == "Q564954"
    assert got.extra is not None and got.extra["doaj"]["seal"] is True
    assert got.extra["abbrev"] == "PLoS ONE" and got.updated is not None
    assert got.updated.year == 2026
    doaj = Container.model_validate(DOAJ)
    assert doaj.container_type == "journal" and doaj.extra is not None
    assert doaj.extra["country_name"]


def test_a_creator_and_a_file_parse():
    creator = Creator.model_validate(CREATOR)
    assert creator.display_name == "Josiah Carberry"
    assert creator.orcid == "0000-0002-1825-0097"
    file = File.model_validate(FILE)
    assert file.mimetype == "application/pdf" and file.size_bytes is not None
    assert file.size_bytes > 0 and len(file.sha1 or "") == 40
    assert len(file.sha256 or "") == 64 and len(file.md5 or "") == 32
    assert len(file.releases) == 1
    release = file.releases[0]
    assert release.extids[0].release_id == release.id
    assert all(isinstance(u, FileUrl) for u in file.urls)
    assert file.capture_urls
    assert all(u.startswith("https://web.archive.org/web/") for u in file.capture_urls)
    for location in file.urls:
        if location.url not in file.capture_urls:
            assert location.rel not in {"wayback", "webarchive"}


def test_a_capture_reads_its_parts_from_the_location():
    plain = FulltextCapture.from_location(
        "https://web.archive.org/web/20171112043533/https://core.ac.uk/download/pdf/12211618.pdf"
    )
    assert plain.timestamp == "20171112043533"
    assert plain.original_url == "https://core.ac.uk/download/pdf/12211618.pdf"
    assert plain.captured_at == datetime(2017, 11, 12, 4, 35, 33, tzinfo=UTC)
    assert plain.raw_url.endswith(
        "20171112043533id_/https://core.ac.uk/download/pdf/12211618.pdf"
    )
    elsewhere = FulltextCapture.from_location("https://example.org/paper.pdf")
    assert elsewhere.timestamp is None and elsewhere.original_url is None
    assert elsewhere.captured_at is None
    assert elsewhere.raw_url == "https://example.org/paper.pdf"
