"""The table models and the bulk CSV reader against real payloads.

The fixture ``bulk_850.csv`` is a verbatim ``bulk-csv`` download of DBH
table 850 (publishers) from the HK-dir kanalregister API
(https://kanalregister.hkdir.no/). The data is licensed under the Norsk
lisens for offentlige data (CC BY 4.0); HK-dir/DBH must be named as the
source. ``journal_insects.json`` is a trimmed real row of table 851.
"""

import json

import pytest

from bibliofabric.exceptions import ValidationError
from bibliofabric.hkdir import (
    DbhFilter,
    DbhFilterSet,
    Journal,
    JournalLevel,
    Publisher,
    PublisherLevel,
    iter_table_csv,
)

from .conftest import FIXTURES, journal_record, load_fixture, publisher_record


def test_journal_validates_a_real_record():
    record = load_fixture("journal_insects.json")
    journal = Journal.model_validate(record)
    assert journal.tidsskrift_id == "478900"
    assert journal.original_tittel == "Insects"
    assert journal.online_issn == "2075-4450"
    assert journal.print_issn is None
    assert journal.aktiv is True
    assert journal.sprak == "Engelsk"
    assert journal.levels[2026] == "1"
    assert journal.levels[2027] == "0"
    assert 2011 not in journal.levels


def test_journal_accepts_strings_for_the_flag_and_blank_cells():
    journal = Journal.model_validate(journal_record(Aktiv="0", Land="", Url=""))
    assert journal.aktiv is False
    assert journal.url is None


def test_publisher_validates_a_real_record():
    publisher = Publisher.model_validate(publisher_record())
    assert publisher.forlag_id == "4813"
    assert publisher.land == "Norge"
    assert publisher.isbn_prefix is None
    assert publisher.levels == {2026: "0"}


def test_level_rows_validate_the_real_column_names():
    publisher_level = PublisherLevel.model_validate(
        {
            "Forlag id": "4813",
            "År": "2008",
            "Nivå": "0",
            "Internasjonal tittel": "University of Bergen",
        }
    )
    journal_level = JournalLevel.model_validate(
        {
            "År": "2024",
            "Tidsskrift id": "478900",
            "Nivå": "1",
            "Internasjonal tittel": "Insects",
        }
    )
    assert publisher_level.year == 2008
    assert publisher_level.level == "0"
    assert journal_level.tidsskrift_id == "478900"
    assert journal_level.year == 2024
    assert journal_level.internasjonal_tittel == "Insects"


def test_level_accepts_a_blank_nivaa():
    level = JournalLevel.model_validate(
        {
            "År": "2024",
            "Tidsskrift id": "478900",
            "Nivå": "",
            "Internasjonal tittel": "Insects",
        }
    )
    assert level.level is None


def test_level_accepts_a_channel_that_was_never_assessed():
    level = JournalLevel.model_validate(
        {
            "År": "",
            "Tidsskrift id": "435968",
            "Nivå": "",
            "Internasjonal tittel": "The Sports Historian",
        }
    )
    assert level.year is None
    assert level.level is None


def test_dbh_filter_serializes_to_the_wire_shape():
    clause = DbhFilter(
        variabel="Sist endret",
        filter="between",
        values=["Jan 01 2026", "Jun 30 2026"],
    )
    assert clause.model_dump(mode="json") == {
        "variabel": "Sist endret",
        "selection": {
            "filter": "between",
            "values": ["Jan 01 2026", "Jun 30 2026"],
            "exclude": [],
        },
    }
    filter_set = DbhFilterSet([clause])
    assert filter_set.model_dump(mode="json") == [clause.model_dump(mode="json")]
    assert len(filter_set) == 1


def test_iter_table_csv_reads_the_real_bulk_fixture():
    path = FIXTURES / "bulk_850.csv"
    records = list(iter_table_csv(path, Publisher))
    assert len(records) == 3362
    first = records[0]
    assert isinstance(first, Publisher)
    assert first.forlag_id == "4813"
    assert first.original_tittel == "Universitetet i Bergen"
    assert first.land == "Norge"


def test_iter_table_csv_yields_nothing_for_an_empty_file(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_bytes(b"")
    assert list(iter_table_csv(path, Publisher)) == []


def test_iter_table_csv_raises_a_typed_error_for_a_bad_row(tmp_path):
    path = tmp_path / "broken.csv"
    path.write_text(
        'Forlag id,Original tittel,Aktiv,År\n"4813","UiB","1"\n',
        encoding="utf-8",
    )
    with pytest.raises(ValidationError) as info:
        list(iter_table_csv(path, Publisher))
    assert info.value.raw == {
        "Forlag id": "4813",
        "Original tittel": "UiB",
        "Aktiv": "1",
        "År": "",
    }


def test_extra_keys_do_not_leak_into_a_fixture_roundtrip():
    record = journal_record()
    journal = Journal.model_validate(record)
    dumped = json.loads(journal.model_dump_json(by_alias=True))
    assert dumped["Tidsskrift id"] == "478900"
    assert dumped["Nivå 2026"] == "1"
