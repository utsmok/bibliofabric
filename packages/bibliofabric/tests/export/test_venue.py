"""Venue writers: @periodical entries, RIS records, ISSN order, and keys."""

from dataclasses import replace

import pytest

from bibliofabric.export import (
    ExportVenue,
    _util,
    as_record,
    as_venue,
    venue_issns,
    venue_to_bibtex,
    venue_to_ris,
)

VENUE = ExportVenue(
    title="Nature",
    issn_l="0028-0836",
    issns=("0028-0836", "1476-4687"),
    publisher="Springer Nature",
    url="https://www.nature.com/nature/",
)

FULL_ENTRY = """@periodical{nature,
  title = {Nature},
  publisher = {Springer Nature},
  issn = {0028-0836 1476-4687},
  url = {https://www.nature.com/nature/},
}
"""

FULL_RECORD = """TY  - JOUR
TI  - Nature
JO  - Nature
JF  - Nature
SN  - 0028-0836
SN  - 1476-4687
PB  - Springer Nature
UR  - https://www.nature.com/nature/
ER  -
"""


def test_bibtex_full_entry_field_mapping() -> None:
    assert venue_to_bibtex([VENUE]) == FULL_ENTRY


def test_ris_full_record_field_mapping() -> None:
    assert venue_to_ris([VENUE]) == FULL_RECORD


def test_ris_newlines_in_title_flatten_to_spaces() -> None:
    record = venue_to_ris([ExportVenue(title="Journal\r\nof\nThings")])
    assert (
        "TY  - JOUR\nTI  - Journal of Things\nJO  - Journal of Things"
        "\nJF  - Journal of Things\n"
    ) in record
    assert record.count("\n") == 5


def test_issn_l_comes_first_and_duplicates_drop() -> None:
    assert venue_issns(VENUE) == ("0028-0836", "1476-4687")
    assert venue_issns(replace(VENUE, issn_l=None)) == ("0028-0836", "1476-4687")
    assert venue_issns(replace(VENUE, issn_l="1476-4687")) == ("1476-4687", "0028-0836")


def test_minimal_venue_writes_title_only_lines() -> None:
    assert (
        venue_to_bibtex([ExportVenue(title="Neuron")])
        == "@periodical{neuron,\n  title = {Neuron},\n}\n"
    )
    assert (
        venue_to_ris([ExportVenue(title="Neuron")])
        == "TY  - JOUR\nTI  - Neuron\nJO  - Neuron\nJF  - Neuron\nER  -\n"
    )


def test_escapes_tex_special_characters() -> None:
    entry = venue_to_bibtex([ExportVenue(title="Planning & Zoning 50% (C&D)")])
    assert "title = {Planning \\& Zoning 50\\% (C\\&D)}," in entry


def test_keeps_non_ascii_titles_verbatim() -> None:
    entry = venue_to_bibtex([ExportVenue(title="Zeitschrift für Bibliothekswesen")])
    assert "title = {Zeitschrift für Bibliothekswesen}," in entry
    assert "@periodical{zeitschrift," in entry


def test_colliding_keys_get_letter_suffixes() -> None:
    source = venue_to_bibtex(
        [
            ExportVenue(title="Nature"),
            ExportVenue(title="Na:ture"),
            ExportVenue(title="Nature Methods"),
        ]
    )
    assert "@periodical{nature," in source
    assert "@periodical{naturea," in source
    assert "@periodical{natureb," in source


def test_as_venue_identity_and_unknown_type() -> None:
    assert as_venue(VENUE) is VENUE
    with pytest.raises(TypeError, match="no venue adapter"):
        as_venue(object())


def test_work_writers_reject_venues() -> None:
    with pytest.raises(TypeError, match="no export adapter"):
        as_record(VENUE)


def test_more_than_27_colliding_venue_keys_use_bijective_base26_suffixes() -> None:
    venues = [ExportVenue(title=f"Nature {i}") for i in range(54)]
    output = venue_to_bibtex(venues)
    keys = [
        line.split("{", 1)[1].removesuffix(",")
        for line in output.splitlines()
        if line.startswith("@")
    ]
    assert len(keys) == 54
    assert len(set(keys)) == 54
    assert keys[0] == "nature"
    assert keys[1] == "naturea"
    assert keys[26] == "naturez"
    assert keys[27] == "natureaa"
    assert keys[28] == "natureab"
    assert keys[52] == "natureaz"
    assert keys[53] == "natureba"
    assert all(key.islower() and key.isalpha() for key in keys)


def test_preoccupied_suffixed_venue_key_advances_cursor() -> None:
    venues = [
        ExportVenue(title="Naturea"),
        ExportVenue(title="Nature"),
        ExportVenue(title="Nature Methods"),
        ExportVenue(title="Nature Reviews"),
    ]
    output = venue_to_bibtex(venues)
    keys = [
        line.split("{", 1)[1].removesuffix(",")
        for line in output.splitlines()
        if line.startswith("@")
    ]
    assert keys == ["naturea", "nature", "natureb", "naturec"]


def test_colliding_venue_keys_call_alpha_suffix_linearly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = 0
    original = _util._alpha_suffix

    def counting_alpha_suffix(index: int) -> str:
        nonlocal calls
        calls += 1
        return original(index)

    monkeypatch.setattr(_util, "_alpha_suffix", counting_alpha_suffix)

    count = 100
    output = venue_to_bibtex([ExportVenue(title=f"Nature {i}") for i in range(count)])
    keys = [
        line.split("{", 1)[1].removesuffix(",")
        for line in output.splitlines()
        if line.startswith("@")
    ]
    assert len(keys) == count
    assert len(set(keys)) == count
    assert calls == count - 1
