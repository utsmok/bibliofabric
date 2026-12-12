"""Model parsing against trimmed real-API payloads."""

import pytest

from bibliofabric.exceptions import APIError
from bibliofabric.semanticscholar import (
    Author,
    Citation,
    CitationContext,
    ExternalIds,
    Paper,
    PaperMatch,
    Patent,
    Reference,
    Snippet,
    SnippetOffset,
    SnippetPaper,
    SnippetSearchResult,
)
from bibliofabric.semanticscholar.unwrapper import SemanticScholarUnwrapper

from ..conftest import load_fixture

PAPER = load_fixture("paper.json")
CITATIONS = load_fixture("citations.json")
REFERENCES = load_fixture("references.json")
AUTHOR = load_fixture("author.json")
AUTOCOMPLETE = load_fixture("autocomplete.json")
PATENT = load_fixture("patent.json")
SNIPPETS = load_fixture("snippets.json")


def test_paper_parses_every_documented_field():
    paper = Paper.model_validate(PAPER)
    assert paper.paper_id == "a5de30adc5c22bc86e8cfabe7fbd07c052d196a8"
    assert paper.title == "Nanometer scale thermometry in a living cell"
    assert paper.year == 2013
    assert paper.citation_count == 1847
    assert paper.reference_count == 41
    assert paper.influential_citation_count == 29
    assert paper.publication_date is not None
    assert paper.publication_date.isoformat() == PAPER["publicationDate"]
    assert paper.venue == "Nature"
    assert paper.journal is not None
    assert paper.open_access_pdf is not None
    assert paper.open_access_pdf.status == "GREEN"
    assert paper.external_ids is not None
    assert paper.external_ids.doi == "10.1038/nature12373"
    assert paper.external_ids.corpus_id == 4314121
    assert paper.tldr is not None
    assert paper.tldr.text
    assert paper.authors
    assert paper.authors[0].name
    assert paper.s2_fields_of_study
    assert paper.s2_fields_of_study[0].source


def test_paper_accepts_snake_case_and_wire_names():
    by_wire = Paper.model_validate({"paperId": "p1", "citationCount": 5})
    by_field = Paper.model_validate({"paper_id": "p1", "citation_count": 5})
    assert by_wire.paper_id == by_field.paper_id == "p1"
    assert by_wire.citation_count == by_field.citation_count == 5


def test_paper_doi_reads_external_ids():
    paper = Paper.model_validate(PAPER)
    assert paper.doi == "10.1038/nature12373"
    assert Paper.model_validate({"paperId": "p1"}).doi is None


def test_external_ids_keys_are_exact():
    ids = ExternalIds.model_validate(PAPER["externalIds"])
    assert ids.arxiv == "1304.1068"
    assert ids.pubmed == "23903748"
    assert ids.pubmed_central == "4221854"
    assert ids.mag == "2159974629"
    assert ids.dblp is None


def test_paper_tolerates_missing_and_extra_fields():
    paper = Paper.model_validate({"paperId": "abc", "brandNewField": 7})
    assert paper.title is None
    assert paper.model_extra is not None
    assert paper.model_extra["brandNewField"] == 7


def test_paper_citations_and_references_hold_papers():
    paper = Paper.model_validate(
        {
            "paperId": "p0",
            "citations": [{"paperId": "p1"}],
            "references": [{"paperId": "p2"}],
        }
    )
    assert paper.citations[0].paper_id == "p1"
    assert paper.references[0].paper_id == "p2"


def test_citation_and_reference_parse():
    citation = Citation.model_validate(CITATIONS["data"][0])
    assert citation.citing_paper is not None
    assert citation.citing_paper.paper_id
    assert citation.contexts == []
    assert citation.intents == []
    assert citation.is_influential is False
    reference = Reference.model_validate(REFERENCES["data"][0])
    assert reference.cited_paper is not None
    assert reference.cited_paper.paper_id


def test_citation_context_accepts_singular_and_plural_contexts():
    """The spec answers ``context``; captured payloads carry ``contexts``."""
    parsed = CitationContext.model_validate(
        {"context": "Turning parts [5]", "contexts": ["Turning parts [5]"]}
    )
    assert parsed.context == "Turning parts [5]"
    assert parsed.contexts == ["Turning parts [5]"]
    assert CitationContext.model_validate({"contexts": ["a"]}).context is None


def test_author_parses_counts():
    author = Author.model_validate(AUTHOR)
    assert author.author_id == "1741101"
    assert author.name == "Oren Etzioni"
    assert author.h_index == 89
    assert author.paper_count == 262
    assert author.citation_count == 46292


def test_autocomplete_candidates_parse():
    records = AUTOCOMPLETE["matches"]
    paper = Paper.model_validate({"paperId": records[0]["id"]})
    assert paper.paper_id == records[0]["id"]
    assert records[0]["authorsYear"]


def test_patent_parses_minimal_record():
    patent = Patent.model_validate(PATENT)
    assert patent.title
    assert patent.ucid


def test_snippet_result_parses():
    result = SnippetSearchResult.model_validate(SNIPPETS)
    assert result.retrieval_version == 1
    match = result.data[0]
    assert match.score == 0.87
    assert match.snippet is not None
    assert match.snippet.snippet_kind == "bodyText"
    assert match.snippet.snippet_offset == SnippetOffset(start=0, end=61)
    assert match.snippet.annotations is not None
    assert match.snippet.annotations.sentences[0].end == 61
    ref_mention = match.snippet.annotations.ref_mentions[0]
    assert ref_mention.matched_paper_corpus_id == 215416146
    assert match.paper is not None
    assert match.paper.corpus_id == 215416146


def test_snippet_offset_accepts_the_object_and_array_shapes():
    """The spec answers ``{"start", "end"}``; captured payloads carry an array."""
    from_object = Snippet.model_validate({"snippetOffset": {"start": 3, "end": 50}})
    from_array = Snippet.model_validate({"snippetOffset": [3, 50]})
    assert from_object.snippet_offset == from_array.snippet_offset
    assert from_object.snippet_offset == SnippetOffset(start=3, end=50)
    assert Snippet().snippet_offset is None


def test_patent_parses_the_detail_record():
    """``claims`` is one text; the party names are lists of strings."""
    patent = Patent.model_validate(load_fixture("patent_detail.json"))
    assert patent.ucid == "US10296086B2"
    assert patent.claims and patent.claims.startswith("1. A system for processing")
    assert patent.claim_count == 23
    assert patent.inventors == ["Noam Rimon", "Xiaodong (Crusoe) Mao", "Xiaoyong Ye"]
    assert patent.assignees == ["Sony Interactive Entertainment Inc."]
    assert patent.cpc_codes[0] == "G06F3/014"
    assert patent.source == "patent_ontology"
    assert patent.office is None
    assert patent.indexed_at is not None
    assert patent.indexed_at.isoformat() == "2026-10-22"


def test_author_parses_aliases_and_normalized_affiliations():
    """``normalizedAffiliations`` holds ``{rorId, rorDisplayName}`` objects."""
    affiliation = {"rorId": "https://ror.org/01qr0p675", "rorDisplayName": "A lab"}
    author_record = Author.model_validate(
        {
            "authorId": "1741101",
            "aliases": ["O. Etzioni"],
            "normalizedAffiliations": [affiliation],
        }
    )
    assert author_record.aliases == ["O. Etzioni"]
    parsed = author_record.normalized_affiliations[0]
    assert parsed.ror_id == affiliation["rorId"]
    assert parsed.ror_display_name == "A lab"


def test_unwrapper_total_accepts_a_numeric_string():
    assert SemanticScholarUnwrapper().total({"total": "102687"}) == 102687
    assert SemanticScholarUnwrapper().total({"total": None}) is None


@pytest.mark.parametrize("authors", [[{"authorId": "1", "name": "A"}], ["A"]])
def test_snippet_paper_authors_accept_objects_and_strings(authors):
    paper = SnippetPaper.model_validate({"corpusId": 1, "authors": authors})
    assert paper.authors == authors


def test_snippet_retrieval_version_accepts_a_string():
    result = SnippetSearchResult.model_validate({"data": [], "retrievalVersion": "1"})
    assert result.retrieval_version == "1"


def test_paper_match_from_record_splits_match_score():
    record = load_fixture("paper_match.json")["data"][0]
    match = PaperMatch.from_record(record)
    assert match.match_score == 260.92
    assert match.paper is not None
    assert match.paper.paper_id == record["paperId"]
    assert match.paper.match_score is None


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"data": [{"paperId": "a"}], "next": 1, "offset": 0}, 1),
        ({"matches": [{"id": "a"}]}, 1),
        ({"recommendedPapers": [{"paperId": "a"}]}, 1),
        ({"data": []}, 0),
    ],
)
def test_unwrapper_results_shapes(body, expected):
    unwrapper = SemanticScholarUnwrapper()
    assert len(unwrapper.results(body)) == expected


def test_unwrapper_results_raise_for_foreign_bodies():
    unwrapper = SemanticScholarUnwrapper()
    with pytest.raises(APIError):
        unwrapper.results({"paperId": "a"})
    with pytest.raises(APIError):
        unwrapper.results([{"paperId": "a"}])


def test_unwrapper_next_cursor_reads_next_and_token():
    unwrapper = SemanticScholarUnwrapper()
    assert unwrapper.next_cursor({"next": 10}) == "10"
    assert unwrapper.next_cursor({"token": "abc"}) == "abc"
    assert unwrapper.next_cursor({}) is None
    assert unwrapper.total({"total": 5}) == 5
    assert unwrapper.total({}) is None
    assert unwrapper.meta({"data": [], "offset": 0, "next": 5}) == {
        "offset": 0,
        "next": 5,
    }
