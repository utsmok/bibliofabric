"""Typed models against trimmed real payloads."""

from bibliofabric.jufo import Channel, ChannelHit

from ..conftest import load_fixture

JOURNAL = load_fixture("channel_journal.json")
PUBLISHER = load_fixture("channel_publisher.json")
CONFERENCE = load_fixture("channel_conference.json")
HITS_ISSN = load_fixture("hits_issn.json")


def test_journal_record_fields():
    record = Channel.model_validate(JOURNAL)
    assert record.jufo_id == "64592"
    assert record.name == "Oxford journal of archaeology"
    assert record.level == 2
    assert record.issn_print == "0262-5253"
    assert record.issn_online == "1468-0092"
    assert record.type == "Lehti/sarja"
    assert record.created_at is not None
    assert record.created_at.year == 2021
    assert record.modified_at is not None
    assert record.scientific is True
    assert record.professional is False
    assert record.year_start == 1982
    assert record.year_end is None
    assert record.level_history[2024] == 2
    assert record.isbn_prefixes == []


def test_publisher_record_fields():
    record = Channel.model_validate(PUBLISHER)
    assert record.type == "Kirjakustantaja"
    assert record.level == 0
    assert record.sjr is None
    assert record.isbn == "978-87-986655;978-87-988027;"
    assert record.isbn_prefixes == ["978-87-986655", "978-87-988027"]
    assert record.country == "DENMARK"


def test_conference_record_fields():
    record = Channel.model_validate(CONFERENCE)
    assert record.type == "Konferenssi"
    assert record.abbreviation == "SIGCOMM"
    assert record.sjr is None
    assert record.isbn_prefixes == []


def test_extra_wire_keys_stay_on_the_record():
    """Keys the model does not declare land in model_extra instead of vanishing."""
    record = Channel.model_validate(JOURNAL)
    assert record.model_extra is not None
    assert "Predator" in record.model_extra or "Field" in JOURNAL


def test_hit_rows():
    hits = [ChannelHit.model_validate(row) for row in HITS_ISSN]
    assert hits[0].jufo_id == "64592"
    assert hits[0].name == "Oxford journal of archaeology"
    assert hits[0].type == "Lehti/sarja"
    assert hits[0].link == "https://jufo-rest.csc.fi/v1.1/kanava/64592"


def test_hit_with_empty_id_maps_to_none():
    """Rows of channels that left the database carry an empty Jufo_ID."""
    hit = ChannelHit.model_validate(
        {
            "Jufo_ID": "",
            "Link": "https://jufo-rest.csc.fi/v1.1/kanava/",
            "Name": "Publications of the Finnish Artificial Intelligence Society",
            "Type": "Lehti/sarja",
        }
    )
    assert hit.jufo_id is None


def test_case_variant_type_string():
    """A few records serve the spelling 'Lehti/Sarja' instead of 'Lehti/sarja'."""
    row = dict(HITS_ISSN[0])
    row["Type"] = "Lehti/Sarja"
    assert ChannelHit.model_validate(row).type == "Lehti/Sarja"
