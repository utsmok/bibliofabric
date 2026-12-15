"""The aboutness (``/text``) and printed-references routes.

Both tests replay recorded live answers from ``tests/fixtures``.
"""

import pytest

from bibliofabric.openalex import ReferenceLine, TextAboutness

from ..conftest import BASE_URL, load_fixture


async def test_text_parses_a_recorded_answer(client, httpx_mock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/text?title=Machine+learning+approaches+to+"
        "bibliometrics+and+citation+analysis&abstract=Embedding-based+"
        "representations+of+citation+graphs&api_key=test-key",
        json=load_fixture("text_aboutness.json"),
    )
    aboutness = await client.text(
        "Machine learning approaches to bibliometrics and citation analysis",
        abstract="Embedding-based representations of citation graphs",
    )
    assert isinstance(aboutness, TextAboutness)
    assert aboutness.meta is not None
    assert aboutness.meta.keywords_count == 9
    assert aboutness.meta.topics_count == 3
    assert aboutness.keywords[0].id == "https://openalex.org/keywords/bibliometrics"
    assert aboutness.keywords[0].score == pytest.approx(0.811)
    assert aboutness.primary_topic is not None
    assert aboutness.primary_topic.display_name == (
        "scientometrics and bibliometrics research"
    )
    assert aboutness.primary_topic.score == pytest.approx(0.998)
    assert aboutness.primary_topic.subfield is not None
    assert aboutness.primary_topic.subfield.display_name == (
        "Library and Information Sciences"
    )
    assert aboutness.topics[0].id == aboutness.primary_topic.id
    assert aboutness.concepts == []


async def test_reference_lines_parse_a_recorded_answer(client, httpx_mock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works/W2741809807/references?api_key=test-key",
        json=load_fixture("references.json"),
    )
    lines = await client.works.reference_lines("W2741809807")
    assert len(lines) == 3
    assert all(isinstance(line, ReferenceLine) for line in lines)
    assert lines[0].raw_reference_string.startswith("Anderson. 2017.")
    assert lines[0].raw_doi is None
    assert lines[0].work_id is None
    assert lines[2].work_id == "https://openalex.org/W3012252063"
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/works/W2741809807/references"
