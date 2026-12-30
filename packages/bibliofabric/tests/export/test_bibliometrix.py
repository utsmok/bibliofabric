"""Bibliometrix writer: columns and value formats on an OpenAlex fixture."""

import json
from pathlib import Path

import pytest

from bibliofabric.export import ExportAuthor, ExportRecord, _util, to_bibliometrix
from bibliofabric.openalex import Work  # importing the client registers its adapter

FIXTURE = Path(__file__).resolve().parents[1] / "openalex" / "fixtures" / "work.json"
ROW = to_bibliometrix([Work.model_validate(json.loads(FIXTURE.read_text()))])[0]

COLUMNS = (
    "AU",
    "TI",
    "AB",
    "SO",
    "DT",
    "DE",
    "ID",
    "C1",
    "RP",
    "CR",
    "DB",
    "DI",
    "JI",
    "J9",
    "LA",
    "VL",
    "IS",
    "BP",
    "EP",
    "PB",
    "PY",
    "TC",
    "SR",
    "SR_FULL",
)


def test_row_carries_exactly_the_bibliometrix_columns() -> None:
    assert tuple(ROW) == COLUMNS


def test_upper_case_and_semicolon_joined_values() -> None:
    assert ROW["AU"] == "HEATHER PIWOWAR; JASON PRIEM; VINCENT LARIVIÈRE"
    assert str(ROW["TI"]).startswith("THE STATE OF OA:")
    assert ROW["SO"] == "PEERJ"
    assert ROW["DT"] == "ARTICLE"
    assert ROW["DB"] == "OPENALEX"
    assert str(ROW["ID"]).startswith("OPEN ACCESS; ")


def test_bibliographic_values() -> None:
    assert ROW["DI"] == "10.7717/peerj.4375"
    assert ROW["PY"] == 2018
    assert ROW["TC"] == 1729
    assert ROW["LA"] == "en"
    assert str(ROW["CR"]).startswith("W1560783210;")
    assert ROW["SR"] == ROW["SR_FULL"] == "Heather Piwowar, 2018, PeerJ"
    assert ROW["RP"] == str(ROW["C1"]).split("; ")[0]
    assert ROW["JI"] == ""


def test_empty_input_renders_no_rows() -> None:
    assert to_bibliometrix([]) == []


def test_more_than_27_colliding_sr_values_use_bijective_base26_suffixes() -> None:
    base = ExportRecord(
        title="Same paper",
        authors=(ExportAuthor(name="Doe, Jane", family="Doe", given="Jane"),),
        year=2026,
        venue="PeerJ",
    )
    rows = to_bibliometrix([base] * 54)
    srs = [str(row["SR"]) for row in rows]
    assert len(srs) == 54
    assert len(set(srs)) == 54
    prefix = "Doe, Jane, 2026, PeerJ"
    assert srs[0] == prefix
    assert srs[1] == f"{prefix}-a"
    assert srs[26] == f"{prefix}-z"
    assert srs[27] == f"{prefix}-aa"
    assert srs[28] == f"{prefix}-ab"
    assert srs[52] == f"{prefix}-az"
    assert srs[53] == f"{prefix}-ba"


def test_preoccupied_suffixed_sr_key_advances_cursor() -> None:
    author = ExportAuthor(name="Doe, Jane", family="Doe", given="Jane")
    records = [
        ExportRecord(title="First", authors=(author,), year=2026, venue="PeerJ-a"),
        ExportRecord(title="Second", authors=(author,), year=2026, venue="PeerJ"),
        ExportRecord(title="Third", authors=(author,), year=2026, venue="PeerJ"),
        ExportRecord(title="Fourth", authors=(author,), year=2026, venue="PeerJ"),
    ]
    srs = [str(row["SR"]) for row in to_bibliometrix(records)]
    assert srs == [
        "Doe, Jane, 2026, PeerJ-a",
        "Doe, Jane, 2026, PeerJ",
        "Doe, Jane, 2026, PeerJ-b",
        "Doe, Jane, 2026, PeerJ-c",
    ]


def test_colliding_sr_values_call_alpha_suffix_linearly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = 0
    original = _util._alpha_suffix

    def counting_alpha_suffix(index: int) -> str:
        nonlocal calls
        calls += 1
        return original(index)

    monkeypatch.setattr(_util, "_alpha_suffix", counting_alpha_suffix)

    base = ExportRecord(
        title="Same paper",
        authors=(ExportAuthor(name="Doe, Jane", family="Doe", given="Jane"),),
        year=2026,
        venue="PeerJ",
    )
    count = 100
    rows = to_bibliometrix([base] * count)
    srs = [str(row["SR"]) for row in rows]
    assert len(srs) == count
    assert len(set(srs)) == count
    assert calls == count - 1
