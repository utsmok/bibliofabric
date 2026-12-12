"""Bibliometrix writer: columns and value formats on an OpenAlex fixture."""

import json
from pathlib import Path

from bibliofabric.export import to_bibliometrix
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
