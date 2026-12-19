"""Web of Science writer: header, tags, and framing against the isi2df parser."""

from dataclasses import replace

from bibliofabric.export import ExportAuthor, ExportRecord, to_wos

BASE = ExportRecord(
    title="A study of open access",
    type="article",
    authors=(
        ExportAuthor(
            name="Kucsko, Guido",
            family="Kucsko",
            given="Guido",
            orcid="0000-0002-1825-0097",
            affiliations=("University of Graz",),
        ),
        ExportAuthor(name="PeerJ Editor"),
    ),
    year=2018,
    venue="PeerJ",
    volume="6",
    issue="7460",
    first_page="54",
    last_page="58",
    doi="10.7717/peerj.4375",
    pmid="29456894",
    abstract="We survey open access.",
    keywords=("open access", "peer review"),
    language="en",
    cited_by_count=100,
)

EXPECTED_LINES = [
    "FN Clarivate Analytics Web of Science",
    "VR 1.0",
    "PT J",
    "AU Kucsko, G.",
    "AU PeerJ Editor",
    "AF Kucsko, Guido",
    "AF PeerJ Editor",
    "TI A study of open access",
    "SO PeerJ",
    "LA English",
    "DT Article",
    "DE open access; peer review",
    "ID open access; peer review",
    "AB We survey open access.",
    "C1 Kucsko, Guido; University of Graz.[Author]",
    "OI Kucsko, Guido; 0000-0002-1825-0097",
    "TC 100",
    "PY 2018",
    "VL 6",
    "IS 7460",
    "BP 54",
    "EP 58",
    "DI 10.7717/peerj.4375",
    "UT doi:10.7717/peerj.4375",
    "PM 29456894",
    "ER",
    "",
    "EF",
]


def test_full_record_with_header_and_ef() -> None:
    assert to_wos([BASE]) == "\r\n".join(EXPECTED_LINES) + "\r\n"


def test_line_endings_are_crlf() -> None:
    output = to_wos([BASE])
    assert "\r\n" in output
    assert output.replace("\r\n", "").count("\n") == 0


def test_document_type_map() -> None:
    types = {
        "book": ("PT B", "DT Book"),
        "chapter": ("PT B", "DT Book Chapter"),
        "conference-paper": ("PT C", "DT Proceedings Paper"),
        "dataset": ("PT J", "DT Data Paper"),
        "preprint": ("PT J", "DT Preprint"),
        "report": ("PT J", "DT Report"),
        "thesis": ("PT T", "DT Thesis"),
        "software": ("PT J", "DT Software"),
        "other": ("PT J", "DT Article"),
    }
    for work_type, (pt, dt) in types.items():
        output = to_wos([replace(BASE, type=work_type)])
        assert f"{pt}\r\n" in output, work_type
        assert f"{dt}\r\n" in output, work_type


def test_two_records_frame_with_blank_line() -> None:
    output = to_wos([BASE, replace(BASE, doi="10.1/other")])
    assert output.count("PT J") == 2
    assert "\r\n\r\n" in output
    assert output.count("ER\r\n") == 2


def test_empty_input_renders_nothing() -> None:
    assert to_wos([]) == ""


def test_single_line_fields_flatten_embedded_newlines() -> None:
    record = replace(
        BASE,
        title="Line one\nLine two\r\nLine three",
        venue="PeerJ\nOpen",
        abstract="First sentence.\nSecond sentence.",
        keywords=("open\naccess", "peer\r\nreview"),
        authors=(
            ExportAuthor(
                name="Kucsko, Guido",
                family="Kucsko",
                given="Guido",
                affiliations=("University\nof Graz",),
            ),
        ),
        references=("Doe 2020\n10.1/example",),
    )
    lines = to_wos([record]).splitlines()
    assert lines[0] == "FN Clarivate Analytics Web of Science"
    assert lines[1] == "VR 1.0"
    assert "TI Line one Line two Line three" in lines
    assert "SO PeerJ Open" in lines
    assert "AB First sentence. Second sentence." in lines
    assert "DE open access; peer review" in lines
    assert "ID open access; peer review" in lines
    assert "C1 Kucsko, Guido; University of Graz.[Author]" in lines
    assert "CR Doe 2020 10.1/example" in lines
    assert lines[-2] == ""
    assert lines[-1] == "EF"
    assert lines[-3] == "ER"
