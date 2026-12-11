"""Regression tests for mirabel review fixes."""

import pytest
from pydantic import SecretStr

from bibliofabric import APIError, ConfigurationError, NotFoundError
from bibliofabric.mirabel import MirabelClient, MirabelSettings


def _client(*, partner_key: str | None = None) -> MirabelClient:
    return MirabelClient(
        settings=MirabelSettings(
            _env_file=None,
            max_requests_per_second=None,
            partner_key=SecretStr(partner_key) if partner_key else None,
        )
    )


async def test_partner_key_is_secret_and_redacted() -> None:
    settings = MirabelSettings(_env_file=None, partner_key=SecretStr("secret-key"))
    assert "secret-key" not in repr(settings)
    async with _client(partner_key="secret-key") as client:
        assert "partenaire" in client._redacted_query_params


async def test_titres_count_is_unsupported() -> None:
    async with _client() as client:
        with pytest.raises(ConfigurationError):
            await client.titres.count()


async def test_get_detail_checks_final_response_after_three_hops(httpx_mock) -> None:
    httpx_mock.add_response(status_code=301, json={"nouvelid": 2})
    httpx_mock.add_response(status_code=301, json={"nouvelid": 3})
    httpx_mock.add_response(status_code=301, json={"nouvelid": 4})
    httpx_mock.add_response(status_code=200, json={"id": 4, "titre": "Final"})
    async with _client() as client:
        titre = await client.titres.get(1)
    assert titre.id == 4


async def test_editeurs_and_themes_encode_path_segments(httpx_mock) -> None:
    httpx_mock.add_response(status_code=404, json={})
    httpx_mock.add_response(json=[])
    async with _client() as client:
        with pytest.raises(NotFoundError):
            await client.editeurs.by_idref("12/34")
        await client.themes.by_revue("56/78")
    reqs = httpx_mock.get_requests()
    assert "editeurs/idref/12%2F34" in str(reqs[0].url)
    assert "themes/revue/56%2F78" in str(reqs[1].url)


async def test_bool_filters_serialize_as_1_and_0(httpx_mock) -> None:
    # The dialect's bool_param_style drives the conversion, and string
    # values keep their spelling.
    httpx_mock.add_response(json=[])
    async with _client() as client:
        await client.titres.search({"actif": True, "titre": "true"})
    params = dict(httpx_mock.get_requests()[-1].url.params)
    assert params["actif"] == "1"
    assert params["titre"] == "true"


async def test_a_non_array_mes_body_raises_api_error(httpx_mock) -> None:
    """A wrong-shape partner answer must not read as an empty list."""
    async with _client(partner_key="key") as client:
        httpx_mock.add_response(json={"message": "not an array"})
        with pytest.raises(APIError, match="Expected a JSON array"):
            await client.mes.acces()


async def test_a_non_object_mes_record_raises_api_error(httpx_mock) -> None:
    async with _client(partner_key="key") as client:
        httpx_mock.add_response(json=[{"code": "A"}, "not-a-record"])
        with pytest.raises(APIError, match="not a JSON object"):
            await client.mes.titres()


async def test_a_non_array_grappe_body_raises_api_error(httpx_mock) -> None:
    """A broken grappe answer must not read as a grappe without themes."""
    async with _client() as client:
        httpx_mock.add_response(json={"erreur": "unknown grappe"})
        with pytest.raises(APIError, match="Expected a JSON array"):
            await client.themes.by_grappe("123")
