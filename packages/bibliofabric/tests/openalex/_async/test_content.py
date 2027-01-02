"""The paid content helpers: ``paid_pdf_availability`` and ``buy_content_pdf``.

pytest-httpx answers are registered without URLs, because the ``api_key``
auth parameter breaks URL matchers; the tests read the outgoing requests.
"""

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError, RateLimitError
from bibliofabric.openalex import OpenAlexClient, PaidPdfAvailability

from ..conftest import envelope

PDF = b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<<>>\nendobj\n%%EOF\n"


def content_record(
    doi: str, work_id: str, *, type: str = "article", pdf: bool = True
) -> dict:
    """Build one work record in the shape ``select=id,doi,type,has_content,...`` answers."""
    return {
        "id": f"https://openalex.org/{work_id}",
        "doi": f"https://doi.org/{doi}",
        "type": type,
        "has_content": {"pdf": pdf, "grobid_xml": False},
        "primary_location": {"source": {"display_name": "PeerJ"}},
    }


# --- paid_pdf_availability ---------------------------------------------


async def test_paid_pdf_availability_sends_one_filter_and_returns_rows(
    client, httpx_mock
):
    httpx_mock.add_response(
        json=envelope(
            [
                content_record("10.7717/peerj.4375", "W2741809807"),
                content_record(
                    "10.1038/nature12373",
                    "W2087258785",
                    type="supplementary-materials",
                    pdf=False,
                ),
            ],
            count=2,
        )
    )
    rows = await client.works.paid_pdf_availability(
        ["https://doi.org/10.7717/PEERJ.4375", "10.1038/nature12373"]
    )
    params = dict(httpx_mock.get_requests()[-1].url.params)
    assert params["filter"] == "doi:10.7717/peerj.4375|10.1038/nature12373"
    assert params["select"] == "id,doi,type,has_content,primary_location"
    assert params["per_page"] == "100"
    assert [row.doi for row in rows] == ["10.7717/peerj.4375", "10.1038/nature12373"]
    paper, supplement = rows
    assert isinstance(paper, PaidPdfAvailability)
    assert paper.id == "https://openalex.org/W2741809807"
    assert paper.type == "article"
    assert paper.journal == "PeerJ"
    assert paper.has_content is True
    assert supplement.type == "supplementary-materials"
    assert supplement.has_content is False


async def test_paid_pdf_availability_chunks_50_dois_and_leaves_unknown_out(
    client, httpx_mock
):
    dois = [f"10.1000/unknown{i}" for i in range(51)]
    # Chunks run concurrently, so each answer depends on its request.
    httpx_mock.add_callback(
        lambda request: httpx.Response(
            200,
            json=envelope([content_record("10.1000/unknown7", "W7")], count=1)
            if "unknown7|" in request.url.params["filter"]
            else envelope([], count=0),
        ),
        is_reusable=True,
    )
    rows = await client.works.paid_pdf_availability(dois)
    filters = sorted(
        (r.url.params["filter"] for r in httpx_mock.get_requests()),
        key=len,
        reverse=True,
    )
    assert len(filters) == 2
    assert len(filters[0].removeprefix("doi:").split("|")) == 50
    assert filters[1] == "doi:10.1000/unknown50"
    assert [(row.doi, row.id) for row in rows] == [
        ("10.1000/unknown7", "https://openalex.org/W7")
    ]


async def test_paid_pdf_availability_reports_a_missing_flag_as_none(client, httpx_mock):
    record = content_record("10.1000/x", "W1")
    del record["has_content"]
    httpx_mock.add_response(json=envelope([record], count=1))
    rows = await client.works.paid_pdf_availability(["10.1000/x"])
    assert rows[0].has_content is None


# --- buy_content_pdf ----------------------------------------------------


async def test_buy_content_pdf_sends_the_settings_key_as_query_parameter(
    client, httpx_mock
):
    httpx_mock.add_response(content=PDF, headers={"content-type": "application/pdf"})
    data = await client.works.buy_content_pdf("https://openalex.org/W2741809807")
    assert data == PDF
    request = httpx_mock.get_requests()[-1]
    assert str(request.url) == (
        "https://content.openalex.org/works/W2741809807.pdf?api_key=test-key"
    )


async def test_buy_content_pdf_accepts_the_key_of_the_client_passed_again(
    client, httpx_mock
):
    httpx_mock.add_response(content=PDF)
    await client.works.buy_content_pdf("W2741809807", api_key="test-key")
    assert dict(httpx_mock.get_requests()[-1].url.params) == {"api_key": "test-key"}


async def test_buy_content_pdf_rejects_another_key_on_a_query_client(
    client, httpx_mock
):
    # The client's auth merges its own api_key into every request, so another
    # key would never reach OpenAlex while the call still spent credit.
    with pytest.raises(ConfigurationError, match="would replace the api_key"):
        await client.works.buy_content_pdf("W2741809807", api_key="other-key")
    assert httpx_mock.get_requests() == []


async def test_buy_content_pdf_sends_an_explicit_key_from_a_keyless_client(
    httpx_mock, settings
):
    keyless = OpenAlexClient(settings=settings.model_copy(update={"api_key": None}))
    httpx_mock.add_response(content=PDF)
    data = await keyless.works.buy_content_pdf("W2741809807", api_key="other-key")
    assert data == PDF
    request = httpx_mock.get_requests()[-1]
    assert dict(request.url.params) == {"api_key": "other-key"}
    assert "authorization" not in request.headers


async def test_buy_content_pdf_uses_a_key_given_to_the_constructor(
    httpx_mock, settings
):
    keyed = OpenAlexClient(
        settings=settings.model_copy(update={"api_key": None}), api_key="ctor-key"
    )
    httpx_mock.add_response(content=PDF)
    await keyed.works.buy_content_pdf("W2741809807")
    assert dict(httpx_mock.get_requests()[-1].url.params) == {"api_key": "ctor-key"}


async def test_buy_content_pdf_sends_the_key_as_a_query_parameter_on_a_bearer_client(
    httpx_mock, settings
):
    bearer = OpenAlexClient(
        settings=settings.model_copy(update={"auth_scheme": "bearer"})
    )
    httpx_mock.add_response(content=PDF)
    await bearer.works.buy_content_pdf("W2741809807")
    request = httpx_mock.get_requests()[-1]
    # The content endpoint reads the key from the query string only.
    assert dict(request.url.params) == {"api_key": "test-key"}
    assert request.headers["authorization"] == "Bearer test-key"


async def test_buy_content_pdf_needs_a_key(httpx_mock, settings):
    keyless = OpenAlexClient(settings=settings.model_copy(update={"api_key": None}))
    with pytest.raises(ConfigurationError, match="needs an OpenAlex API key"):
        await keyless.works.buy_content_pdf("W2741809807")
    assert httpx_mock.get_requests() == []


async def test_buy_content_pdf_rejects_a_doi_before_sending(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="OpenAlex work id"):
        await client.works.buy_content_pdf("10.7717/peerj.4375")
    assert httpx_mock.get_requests() == []


async def test_buy_content_pdf_raises_when_the_body_is_not_a_pdf(client, httpx_mock):
    httpx_mock.add_response(
        text="<html>Sign in to download</html>",
        headers={"content-type": "text/html"},
    )
    with pytest.raises(APIError, match="other than a PDF") as excinfo:
        await client.works.buy_content_pdf("W2741809807")
    assert excinfo.value.response is not None
    assert "test-key" not in str(excinfo.value)


async def test_buy_content_pdf_does_not_retry_a_daily_budget_429(httpx_mock, settings):
    client = OpenAlexClient(settings=settings.model_copy(update={"max_retries": 2}))
    httpx_mock.add_response(status_code=429, json={"reason": "daily_budget"})
    with pytest.raises(RateLimitError):
        await client.works.buy_content_pdf("W2741809807")
    assert len(httpx_mock.get_requests()) == 1
