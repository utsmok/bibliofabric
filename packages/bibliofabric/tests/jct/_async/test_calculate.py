"""Tests for ``JctClient.calculate``."""

import pytest

from bibliofabric.exceptions import APIError, ConfigurationError

CALC_PAYLOAD = {
    "request": {
        "started": 1797719617203,
        "ended": 1797719619436,
        "took": 2233,
        "journal": [
            {
                "id": "0028-0836",
                "title": "Nature",
                "issn": ["0028-0836", "1476-4687"],
                "publisher": "Springer Science and Business Media LLC",
            }
        ],
        "funder": [
            {
                "id": "netherlandsorganisationforscientificresearchnwo",
                "title": "Netherlands Organisation for Scientific Research",
            }
        ],
        "institution": [{"id": "006hf6230", "title": "University of Twente"}],
        "checks": ["self_archiving", "fully_oa", "ta", "tj"],
    },
    "compliant": True,
    "results": [
        {
            "route": "ta",
            "compliant": "no",
            "issn": ["0028-0836", "1476-4687"],
            "ror": ["006hf6230"],
            "log": [{"code": "TA.NoTA"}],
        },
        {
            "route": "self_archiving",
            "compliant": "yes",
            "qualifications": [{"rights_retention_author_advice": ""}],
            "issn": ["0028-0836", "1476-4687"],
            "ror": "006hf6230",
            "funder": "netherlandsorganisationforscientificresearchnwo",
            "log": [
                {
                    "code": "SA.OABNonCompliant",
                    "parameters": {
                        "licence": [],
                        "embargo": [6],
                        "version": ["publishedVersion"],
                    },
                }
            ],
        },
    ],
}


async def test_calculate_parses_live_shape_and_normalizes_ror(httpx_mock, client):
    httpx_mock.add_response(json=CALC_PAYLOAD)
    result = await client.calculate(
        issn=" 0028-0836 ",
        funder="netherlandsorganisationforscientificresearchnwo",
        ror="https://ror.org/006hf6230",
    )
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/calculate"
    assert request.url.params["issn"] == "0028-0836"
    assert (
        request.url.params["funder"]
        == "netherlandsorganisationforscientificresearchnwo"
    )
    assert request.url.params["ror"] == "006hf6230"
    assert request.headers["accept"] == "application/json"
    assert result.compliant is True
    assert len(result.results) == 2
    assert result.results[0].ror == ["006hf6230"]
    assert result.results[1].ror == "006hf6230"
    assert result.results[1].log[0].code == "SA.OABNonCompliant"


async def test_calculate_without_ror(httpx_mock, client):
    httpx_mock.add_response(json=CALC_PAYLOAD)
    await client.calculate(
        issn="0028-0836",
        funder="europeancommissionhorizoneuropeframeworkprogramme",
    )
    assert "ror" not in httpx_mock.get_requests()[0].url.params


async def test_calculate_rejects_blank_inputs(client):
    with pytest.raises(ConfigurationError, match="issn"):
        await client.calculate(issn="   ", funder="nwo")
    with pytest.raises(ConfigurationError, match="funder"):
        await client.calculate(issn="0028-0836", funder=" ")


async def test_calculate_raises_api_error_on_invalid_funder(httpx_mock, client):
    httpx_mock.add_response(
        status_code=400,
        text="Supplied funder id is not valid.",
        headers={"content-type": "text/plain"},
    )
    with pytest.raises(APIError):
        await client.calculate(issn="0028-0836", funder="bad-funder")
