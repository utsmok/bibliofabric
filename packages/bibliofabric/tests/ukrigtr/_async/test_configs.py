"""Configs and examples routes (mocked)."""

from bibliofabric.ukrigtr import ConfigField, ConfigParameter, Endpoint, ResourceConfig

from ..conftest import load_fixture


async def test_configs_get(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("config_projects.json"))
    config = await client.configs.get("projects")
    assert isinstance(config, ResourceConfig)
    assert isinstance(config.parameters.parameter[0], ConfigParameter)
    values = [parameter.value for parameter in config.parameters.parameter]
    assert values == ["q", "p", "s", "f", "sf", "so"]
    field = config.fields.field[0]
    assert isinstance(field, ConfigField)
    assert field.code == "pro.gr"
    assert field.searched_by_default is True
    path = httpx_mock.get_requests()[0].url.path
    assert path == "/gtr/api/configs/projects"


async def test_examples(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("examples_trimmed.json"))
    endpoints = await client.configs.examples()
    assert len(endpoints) == 2
    assert isinstance(endpoints[0], Endpoint)
    projects = next(e for e in endpoints if e.name == "projects")
    assert projects.example[0].link.rel == "EXAMPLE"
