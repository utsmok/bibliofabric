"""Reading dump archives without loading them whole (pure functions, both variants).

The committed fixture ``v2.16-2026-11-19-ror-data_first50.zip`` holds the
first 50 records of the real data dump ``v2.16-2026-11-19-ror-data.zip``
(2026-11-19 release, Zenodo record
``https://doi.org/10.5281/zenodo.24378467``, downloaded 2026-12-04) and
keeps the real member layout, the JSON record member beside the CSV
flat-file member. ROR publishes the data under CC0 1.0. The remaining
tests build synthetic zips because they cover malformed dumps and stream
behavior a real file never produces: truncated or non-array members,
missing separators between records, member selection between schema
versions, whitespace variations, and records split across read chunks.
"""

import json
import zipfile
from pathlib import Path

import pytest

import bibliofabric.ror.dump as dump_module
from bibliofabric import ConfigurationError
from bibliofabric.ror import (
    Organization,
    compact_external_id,
    index_external_ids,
    iter_dump_records,
)

from .conftest import load_fixture, organization

FIXTURE_ZIP = (
    Path(__file__).parent / "fixtures" / "v2.16-2026-11-19-ror-data_first50.zip"
)
MEMBER = "v2.16-2026-11-19-ror-data.json"
WEIRD_NAME = 'Weird "name" {with} [brackets], commas'


def write_dump(path, payload: bytes, *, member: str = MEMBER) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(member, payload)
        archive.writestr("v2.16-2026-11-19-ror-data.csv", "id,status\n")


def test_iter_dump_records_reads_the_real_dump_fixture():
    records = list(iter_dump_records(FIXTURE_ZIP))

    assert len(records) == 50
    assert records[0].id == "https://ror.org/02d439m40"
    assert records[0].display_name == "University Mental Health Research Institute"
    assert records[0].established == 1989
    assert records[-1].id == "https://ror.org/02ahxbh87"

    grid = index_external_ids(records, "grid")
    assert len(grid) == 50
    assert grid["grid.1088.1"][0].id == "https://ror.org/02d439m40"


def test_iter_dump_records_crosses_chunk_boundaries(tmp_path, monkeypatch):
    """Records split across read chunks still decode, including braces in strings."""
    monkeypatch.setattr(dump_module, "_CHUNK_SIZE", 256)
    records = [
        organization(
            f"{index:08x}",
            names=[{"lang": None, "types": ["alias"], "value": WEIRD_NAME}],
        )
        for index in range(1500)
    ]
    write_dump(tmp_path / "ror.zip", json.dumps(records).encode())

    loaded = list(iter_dump_records(tmp_path / "ror.zip"))

    assert len(loaded) == 1500
    assert loaded[-1].names[0].value == WEIRD_NAME


def test_iter_dump_records_reads_indented_array_layout(tmp_path):
    records = [organization(f"{index:08x}") for index in range(50)]
    write_dump(tmp_path / "ror.zip", json.dumps(records, indent=4).encode())
    assert len(list(iter_dump_records(tmp_path / "ror.zip"))) == 50


def test_iter_dump_records_requires_a_json_member(tmp_path):
    with zipfile.ZipFile(tmp_path / "ror.zip", "w") as archive:
        archive.writestr("ror-data.csv", "id\n")
    with pytest.raises(ConfigurationError, match="no .json member"):
        list(iter_dump_records(tmp_path / "ror.zip"))


def test_iter_dump_records_rejects_non_array_member(tmp_path):
    write_dump(tmp_path / "ror.zip", b'{"id": "https://ror.org/006hf6230"}')
    with pytest.raises(ConfigurationError, match="not a JSON array"):
        list(iter_dump_records(tmp_path / "ror.zip"))


def test_iter_dump_records_reports_truncated_member(tmp_path):
    write_dump(
        tmp_path / "ror.zip", b'[{"id": "https://ror.org/006hf6230"}, {"id": "https'
    )
    with pytest.raises(ConfigurationError, match="truncated or invalid JSON"):
        list(iter_dump_records(tmp_path / "ror.zip"))


def test_index_external_ids_compacts_keys():
    utwente = load_fixture("organization.json")
    nsf = load_fixture("organization_funder.json")
    records = [
        Organization.model_validate(
            organization("006hf6230", external_ids=utwente["external_ids"])
        ),
        Organization.model_validate(
            organization("021nxhr62", external_ids=nsf["external_ids"])
        ),
    ]

    index = index_external_ids(records, "fundref")

    assert set(index) == {
        "501100001834",
        "501100007661",
        "501100009404",
        "501100015450",
        "100000001",
        "100015388",
        "100023581",
    }
    assert index["501100001834"][0].id == "https://ror.org/006hf6230"
    assert index_external_ids([], "grid") == {}


def test_index_external_ids_ignores_other_schemes_and_compacts():
    record = Organization.model_validate(
        organization(
            "006hf6230",
            external_ids=[
                {"type": "wikidata", "all": ["Q1547084"]},
                {"type": "isni", "all": ["0000 0004 0399 8953"]},
            ],
        )
    )
    assert list(index_external_ids([record], "isni")) == ["0000000403998953"]
    assert index_external_ids([record], "fundref") == {}


def test_compact_external_id_strips_hyphens():
    assert compact_external_id("0000-0004-0399-8953") == "0000000403998953"
    assert compact_external_id("0000 0004 0399 8953") == "0000000403998953"
    assert compact_external_id("0000000403998953") == "0000000403998953"


def test_index_external_ids_matches_hyphenated_isni():
    record = Organization.model_validate(
        organization(
            "006hf6230",
            external_ids=[{"type": "isni", "all": ["0000 0004 0399 8953"]}],
        )
    )
    index = index_external_ids([record], "isni")
    assert index[compact_external_id("0000-0004-0399-8953")] == [record]


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(
            b"[" + json.dumps(organization("006hf6230")).encode(),
            id="record_without_closing_bracket",
        ),
        pytest.param(b"[", id="bracket_only_member"),
    ],
)
def test_iter_dump_records_rejects_a_truncated_member(tmp_path, payload):
    """A complete last record without the closing ``]`` is a truncated dump."""
    write_dump(tmp_path / "ror.zip", payload)
    with pytest.raises(ConfigurationError, match="ends before the closing ']'"):
        list(iter_dump_records(tmp_path / "ror.zip"))


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(
            f"[{json.dumps(organization('006hf6230'))} "
            f"{json.dumps(organization('021nxhr62'))}]".encode(),
            id="missing_comma",
        ),
        pytest.param(
            f"[{json.dumps(organization('006hf6230'))}["
            f"{json.dumps(organization('021nxhr62'))}]]".encode(),
            id="stray_bracket",
        ),
    ],
)
def test_iter_dump_records_rejects_missing_separator_between_records(tmp_path, payload):
    write_dump(tmp_path / "ror.zip", payload)
    with pytest.raises(ConfigurationError, match="Expected ',' or '\\]'"):
        list(iter_dump_records(tmp_path / "ror.zip"))


def write_dump_members(path, members: dict[str, bytes | str]) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)


def test_iter_dump_records_prefers_the_schema_v2_member(tmp_path):
    """ROR v1 zips hold a schema v1 JSON member beside the ``*_schema_v2.json`` one."""
    write_dump_members(
        tmp_path / "ror.zip",
        {
            "v1.60-2025-08-14-ror-data_schema_v1.json": b'[{"schema": 1}]',
            "v1.60-2025-08-14-ror-data_schema_v2.json": json.dumps(
                [organization("006hf6230")]
            ).encode(),
            "v1.60-2025-08-14-ror-data.csv": "id\n",
        },
    )
    loaded = list(iter_dump_records(tmp_path / "ror.zip"))
    assert [record.id for record in loaded] == ["https://ror.org/006hf6230"]


def test_iter_dump_records_rejects_several_plain_json_members(tmp_path):
    write_dump_members(
        tmp_path / "ror.zip",
        {
            "first.json": b"[]",
            "second.json": b"[]",
        },
    )
    with pytest.raises(ConfigurationError, match="none ends in _schema_v2.json"):
        list(iter_dump_records(tmp_path / "ror.zip"))
