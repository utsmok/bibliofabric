"""BibTeX writer: escaping, citation keys, entry types, and field mapping."""

from dataclasses import replace

import pytest

from bibliofabric.export import ExportAuthor, ExportRecord, _util, to_bibtex
from bibliofabric.export.bibtex import citation_key

AUTHOR = ExportAuthor(name="Kucsko, Guido", family="Kucsko", given="Guido")

BASE = ExportRecord(
    title="A study of open access",
    type="article",
    authors=(AUTHOR,),
    year=2018,
    venue="PeerJ",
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

FULL_ENTRY = """@article{kucsko2018a,
  author = {Kucsko, Guido},
  title = {A study of open access},
  year = {2018},
  journal = {PeerJ},
  volume = {6},
  number = {7460},
  pages = {54--58},
  publisher = {PeerJ, Inc.},
  doi = {10.7717/peerj.4375},
  url = {https://doi.org/10.7717/peerj.4375},
  issn = {2167-8359},
  isbn = {978-1-119-11191-0},
  abstract = {We survey open access.},
  keywords = {open access, peer review},
  language = {en},
}
"""


def test_full_entry_field_mapping() -> None:
    assert to_bibtex([BASE]) == FULL_ENTRY


def test_escapes_tex_special_characters() -> None:
    entry = to_bibtex([replace(BASE, title=r"Pay {attention} to 50$ and #tags_%~^")])
    assert (
        r"title = {Pay \{attention\} to 50\$ and \#tags\_\%\textasciitilde{}\^{}}"
        in entry
    )


def test_deduplicates_citation_keys_with_letter_suffixes() -> None:
    other = replace(BASE, doi="10.1/other", url=None)
    entry = to_bibtex([BASE, other])
    keys = [
        line.split("{", 1)[1].removesuffix(",")
        for line in entry.splitlines()
        if line.startswith("@")
    ]
    assert keys == ["kucsko2018a", "kucsko2018aa"]


def test_same_list_yields_the_same_keys() -> None:
    other = replace(BASE, doi="10.1/other")
    assert to_bibtex([BASE, other]) == to_bibtex([BASE, other])


def test_entry_types_and_venue_key() -> None:
    chapter = replace(BASE, type="chapter", venue="Open Access Handbook")
    dataset = replace(BASE, type="dataset")
    preprint = replace(BASE, type="preprint")
    entries = to_bibtex([chapter, dataset, preprint])
    assert "@incollection{kucsko2018a," in entries
    assert "booktitle = {Open Access Handbook}" in entries
    assert "@misc{kucsko2018aa," in entries
    assert "@unpublished{kucsko2018ab," in entries


def test_minimal_record_gets_a_stable_key() -> None:
    entry = to_bibtex([ExportRecord()])
    assert entry.startswith("@misc{anonnduntitled,")


def test_empty_input_renders_nothing() -> None:
    assert to_bibtex([]) == ""


def test_more_than_27_colliding_keys_use_bijective_base26_suffixes() -> None:
    records = [replace(BASE, doi=f"10.1/work-{i}", url=None) for i in range(54)]
    output = to_bibtex(records)
    keys = [
        line.split("{", 1)[1].removesuffix(",")
        for line in output.splitlines()
        if line.startswith("@")
    ]
    assert len(keys) == 54
    assert len(set(keys)) == 54
    assert keys[0] == "kucsko2018a"
    assert keys[1] == "kucsko2018aa"
    assert keys[26] == "kucsko2018az"
    assert keys[27] == "kucsko2018aaa"
    assert keys[28] == "kucsko2018aab"
    assert keys[52] == "kucsko2018aaz"
    assert keys[53] == "kucsko2018aba"
    assert all(key.islower() and key.isalnum() for key in keys)


def test_preoccupied_suffixed_key_advances_cursor() -> None:
    records = [
        replace(BASE, title="Naturea paper"),
        replace(BASE, title="Nature first"),
        replace(BASE, title="Nature second"),
        replace(BASE, title="Nature third"),
    ]
    output = to_bibtex(records)
    keys = [
        line.split("{", 1)[1].removesuffix(",")
        for line in output.splitlines()
        if line.startswith("@")
    ]
    assert keys == [
        "kucsko2018naturea",
        "kucsko2018nature",
        "kucsko2018natureb",
        "kucsko2018naturec",
    ]


def test_citation_key_accepts_two_arguments() -> None:
    used: set[str] = set()
    keys = [citation_key(BASE, used) for _ in range(3)]
    assert keys == ["kucsko2018a", "kucsko2018aa", "kucsko2018ab"]


def test_colliding_keys_call_alpha_suffix_linearly(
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
    output = to_bibtex([BASE] * count)
    keys = [
        line.split("{", 1)[1].removesuffix(",")
        for line in output.splitlines()
        if line.startswith("@")
    ]
    assert len(keys) == count
    assert len(set(keys)) == count
    assert calls == count - 1
