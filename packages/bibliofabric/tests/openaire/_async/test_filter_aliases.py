"""Guard against sending V4 filter or sort names the live API dropped.

Graph v4 answers 400 ``Unknown filter field`` for any filter or sort name
its ``?filter=help`` list lacks, and it has renamed those lists twice
(2026-12-09, and again mid-December 2026 when ``ids.doi`` became
``pids.value``). ``fixtures/filter_help_live.json`` records the live lists
per endpoint; these tests check every wire name the filter models and the
resources can send against the recording, so a stale alias fails here
instead of against the production API. Re-record the fixture with
``examples/openaire/check_filters.py`` when the API renames again.
"""

import json

import pytest

from bibliofabric.openaire import (
    DataSourcesFilters,
    DataSourcesResource,
    OrganizationsFilters,
    OrganizationsResource,
    PersonsFilters,
    PersonsResource,
    ProjectsFilters,
    ProjectsResource,
    ResearchProductsFilters,
    ResearchProductsResource,
)
from bibliofabric.openaire._async.resources import _sort_wire_field
from bibliofabric.openaire.filters import GraphFilters

from .conftest import FIXTURES, json_response, load, params_of

HELP = json.loads((FIXTURES / "filter_help_live.json").read_text())

ENDPOINTS = [
    ("research-products", ResearchProductsFilters, ResearchProductsResource),
    ("projects", ProjectsFilters, ProjectsResource),
    ("organizations", OrganizationsFilters, OrganizationsResource),
    ("datasources", DataSourcesFilters, DataSourcesResource),
    ("persons", PersonsFilters, PersonsResource),
]


def _wire_names(model: type[GraphFilters]) -> set[str]:
    """The filter names the model sends: aliases, or plain field names."""
    return {spec.alias or name for name, spec in model.model_fields.items()}


@pytest.mark.parametrize(("endpoint", "model", "resource"), ENDPOINTS)
def test_model_filter_names_are_live(endpoint: str, model, resource) -> None:
    unknown = _wire_names(model) - set(HELP[endpoint]["filter_fields"])
    assert not unknown, (
        f"{model.__name__} sends names the API dropped: {sorted(unknown)}"
    )


@pytest.mark.parametrize(("endpoint", "model", "resource"), ENDPOINTS)
def test_sort_names_are_live(endpoint: str, model, resource) -> None:
    sent = {_sort_wire_field(name) for name in resource.sort_fields}
    unknown = sent - set(HELP[endpoint]["sort_fields"])
    assert not unknown, (
        f"{resource.__name__} sorts by names the API dropped: {sorted(unknown)}"
    )


async def test_doi_get_sends_a_recorded_filter_field(httpx_mock, client) -> None:
    """The DOI lookups of ``get`` and ``batch_get_by_doi`` send a live name.

    Guards the exact regression of issue #26: the methods built their DOI
    path on ``ids.doi``, which the API dropped, and every lookup answered
    400. Both must send a field the recorded help list contains.
    """
    assert "pids.value" in HELP["research-products"]["filter_fields"]
    httpx_mock.add_response(**json_response(load("rp_page.json")))
    await client.research_products.get("10.1038/nature12373")
    assert params_of(httpx_mock.get_requests()[0])["filter"].startswith("pids.value:")

    httpx_mock.add_response(**json_response(load("rp_page.json")))
    await client.research_products.batch_get_by_doi(["10.1038/nature12373"])
    assert params_of(httpx_mock.get_requests()[1])["filter"].startswith("pids.value:")


def test_ror_id_serializes_to_the_wire_name() -> None:
    """``rorId`` joined the live research-products help in December 2026.

    The organizations and projects help lists carry no ROR filter, so only
    the research-products model grows one.
    """
    assert "rorId" in HELP["research-products"]["filter_fields"]
    filters = ResearchProductsFilters(ror_id="https://ror.org/02nrvwj76")
    assert filters.to_expression() == "rorId:https://ror.org/02nrvwj76"
