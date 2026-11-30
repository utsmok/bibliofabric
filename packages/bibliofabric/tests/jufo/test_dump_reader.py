"""Reading the nightly dump zip offline (pure functions, both variants).

The committed fixture ``massa_first200.json.zip`` holds the first 200
records of the real nightly dump
``https://jufo-rest.csc.fi/v1.1/massa.json.zip`` (42,917 records,
downloaded 2026-11-30). The database is maintained by the Publication
Forum (Tieteellisten seurain valtuuskunta) and served by CSC through a
public REST API; the upstream pages name no data license.
"""

import json
import zipfile
from pathlib import Path

import pytest

from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.jufo import Channel, iter_dump_records
from bibliofabric.jufo.dump import _CHUNK_SIZE

FIXTURE_ZIP = Path(__file__).parent / "fixtures" / "massa_first200.json.zip"
MEMBER = "var/www/files/v1.1/massa.json"
WEIRD_NAME = 'Weird "name" {with} [brackets], ääkköset'


def dump_record(record_id: str, **fields) -> dict:
    """Minimal channel record that validates against the model."""
    record = {"Jufo_ID": record_id, "Name": record_id, "Type": "Lehti/sarja"}
    record.update(fields)
    return record


def write_dump(path, payload: bytes, *, member: str = MEMBER) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(member, payload)


def write_dump_members(path, members: dict[str, bytes | str]) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)


def test_iter_dump_records_reads_the_real_dump_fixture():
    records = list(iter_dump_records(FIXTURE_ZIP))
    assert len(records) == 200
    assert all(isinstance(record, Channel) for record in records)
    first = records[0]
    assert first.jufo_id == "5000"
    assert first.name == "Francke Verlag"
    assert first.level == 1
    assert first.scientific is True
    assert first.level_history[2026] == 1
    # The dump-only keys survive on the model as extras.
    assert first.model_extra is not None
    assert first.model_extra["Source"] == "JUFO Publications"
    assert first.model_extra["ReEvaluation"] == "0"
    assert records[-1].jufo_id == "5203"


def test_iter_dump_records_accepts_a_file_object():
    with FIXTURE_ZIP.open("rb") as handle:
        records = list(iter_dump_records(handle))
    assert len(records) == 200
    assert records[0].jufo_id == "5000"


def test_iter_dump_records_crosses_chunk_boundaries(tmp_path, monkeypatch):
    """Records split across read chunks still decode, including braces in strings."""
    monkeypatch.setattr("bibliofabric.jufo.dump._CHUNK_SIZE", 64)
    records = [dump_record(f"{index:05d}", Name=WEIRD_NAME) for index in range(10)]
    write_dump(tmp_path / "jufo.zip", json.dumps(records).encode())
    assert len(list(iter_dump_records(tmp_path / "jufo.zip"))) == 10
    assert _CHUNK_SIZE == 1 << 20


def test_iter_dump_records_reads_indented_array_layout(tmp_path):
    records = [dump_record(f"{index:05d}") for index in range(50)]
    write_dump(tmp_path / "jufo.zip", json.dumps(records, indent=4).encode())
    assert len(list(iter_dump_records(tmp_path / "jufo.zip"))) == 50


def test_iter_dump_records_yields_nothing_for_an_empty_array(tmp_path):
    write_dump(tmp_path / "jufo.zip", b"[]")
    assert list(iter_dump_records(tmp_path / "jufo.zip")) == []


def test_iter_dump_records_requires_a_json_member(tmp_path):
    write_dump_members(tmp_path / "jufo.zip", {"massa.csv": "Jufo_ID\n"})
    with pytest.raises(ConfigurationError, match="no .json member"):
        list(iter_dump_records(tmp_path / "jufo.zip"))


def test_iter_dump_records_rejects_several_json_members(tmp_path):
    write_dump_members(
        tmp_path / "jufo.zip",
        {MEMBER: json.dumps([dump_record("5000")]), "other.json": "[]"},
    )
    with pytest.raises(ConfigurationError, match="holds 2 .json members"):
        list(iter_dump_records(tmp_path / "jufo.zip"))


def test_iter_dump_records_rejects_non_array_member(tmp_path):
    write_dump(tmp_path / "jufo.zip", json.dumps(dump_record("5000")).encode())
    with pytest.raises(ConfigurationError, match="not a JSON array"):
        list(iter_dump_records(tmp_path / "jufo.zip"))


def test_iter_dump_records_reports_truncated_member(tmp_path):
    payload = json.dumps([dump_record("5000"), dump_record("5001")]).encode()
    write_dump(tmp_path / "jufo.zip", payload[:-30])
    with pytest.raises(ConfigurationError, match="truncated or invalid JSON"):
        list(iter_dump_records(tmp_path / "jufo.zip"))


def test_iter_dump_records_rejects_a_member_without_the_closing_bracket(tmp_path):
    """A complete last record without the closing ``]`` is a truncated dump."""
    write_dump(tmp_path / "jufo.zip", json.dumps([dump_record("5000")])[:-1].encode())
    with pytest.raises(ConfigurationError, match="closing ']'"):
        list(iter_dump_records(tmp_path / "jufo.zip"))


def test_iter_dump_records_rejects_missing_separator_between_records(tmp_path):
    payload = (
        "[" + json.dumps(dump_record("5000")) + json.dumps(dump_record("5001")) + "]"
    ).encode()
    write_dump(tmp_path / "jufo.zip", payload)
    with pytest.raises(ConfigurationError, match="Expected ',' or '\\]'"):
        list(iter_dump_records(tmp_path / "jufo.zip"))


def test_iter_dump_records_rejects_content_after_the_closing_bracket(tmp_path):
    write_dump(tmp_path / "jufo.zip", json.dumps([dump_record("5000")]).encode() + b"x")
    with pytest.raises(ConfigurationError, match="continues after the closing"):
        list(iter_dump_records(tmp_path / "jufo.zip"))


def test_iter_dump_records_wraps_record_validation_failures(tmp_path):
    payload = json.dumps([dump_record("5000", Level="high")]).encode()
    write_dump(tmp_path / "jufo.zip", payload)
    with pytest.raises(ValidationError, match="Failed to validate Channel"):
        list(iter_dump_records(tmp_path / "jufo.zip"))
