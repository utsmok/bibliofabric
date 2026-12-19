"""RIS writer: tag layout, record framing, and line endings."""

from dataclasses import replace

from bibliofabric.export import ExportAuthor, ExportRecord, to_ris

BASE = ExportRecord(
    title="A study of open access",
    type="article",
    authors=(
        ExportAuthor(name="Kucsko, Guido", family="Kucsko", given="Guido"),
        ExportAuthor(name="PeerJ Editor"),
    ),
    year=2018,
    date="2018-02-13",
    venue="PeerJ",
    venue_abbreviation="PeerJ",
    volume="6",
    issue="7460",
    first_page="54",
    last_page="58",
    publisher="PeerJ, Inc.",
    doi="10.7717/peerj.4375",
    url="https://doi.org/10.7717/peerj.4375",
    issns=("2167-8359",),
    isbns=("978-1-119-11191-0",),
    abstract="We survey open access.",
    keywords=("open access", "peer review"),
    language="en",
)

EXPECTED = """TY  - JOUR
AU  - Kucsko, Guido
AU  - PeerJ Editor
PY  - 2018
DA  - 2018/02/13
TI  - A study of open access
T2  - PeerJ
JO  - PeerJ
J2  - PeerJ
VL  - 6
IS  - 7460
SP  - 54
EP  - 58
PB  - PeerJ, Inc.
DO  - 10.7717/peerj.4375
UR  - https://doi.org/10.7717/peerj.4375
SN  - 2167-8359
SN  - 978-1-119-11191-0
AB  - We survey open access.
KW  - open access
KW  - peer review
LA  - en
ER  -
"""


def test_full_record_tag_layout() -> None:
    assert to_ris([BASE]) == EXPECTED


def test_line_endings_are_lf() -> None:
    assert "\r" not in to_ris([BASE])


def test_entry_type_tags() -> None:
    types = {
        "book": "BOOK",
        "chapter": "CHAP",
        "conference-paper": "CPAPER",
        "dataset": "DATA",
        "preprint": "UNPD",
        "software": "COMP",
        "report": "RPRT",
        "thesis": "THES",
        "other": "GEN",
    }
    for work_type, tag in types.items():
        output = to_ris([replace(BASE, type=work_type)])
        assert output.startswith(f"TY  - {tag}\n"), work_type


def test_two_records_frame_with_blank_line() -> None:
    output = to_ris([BASE, replace(BASE, doi="10.1/other")])
    assert output.count("TY  - JOUR") == 2
    assert "\n\n" in output
    assert output.endswith("ER  -\n")


def test_empty_input_renders_nothing() -> None:
    assert to_ris([]) == ""


def test_newlines_in_free_text_flatten_to_spaces() -> None:
    record = replace(
        BASE,
        title="A study\r\nof open\naccess",
        authors=(ExportAuthor(name="PeerJ\r\nEditor"),),
        abstract="Line one.\u2028Line two.",
        keywords=("open\raccess",),
    )
    output = to_ris([record])
    assert "TI  - A study of open access\n" in output
    assert "AU  - PeerJ Editor\n" in output
    assert "AB  - Line one. Line two.\n" in output
    assert "KW  - open access\n" in output
    assert all(line[2:5] == "  -" for line in output.splitlines() if line)
