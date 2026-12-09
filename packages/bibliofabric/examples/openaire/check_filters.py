"""Check the OpenAIRE V4 filter and sort models against the live API lists.

Run with
`uv run python packages/bibliofabric/examples/openaire/check_filters.py`.

The Graph API documents the filter and sort names it accepts at
``<endpoint>?filter=help``. It renamed those fields on 2026-12-09 and now
answers 400 ``Unknown filter field`` for the old names, so drift here is a
runtime failure, not a cosmetic gap. For every V4 endpoint with a filter
model this script fetches the live list and reports:

- ``UNKNOWN to the API``: a model filter or sort name the live list lacks.
  Any hit exits 1.
- ``not modelled``: a live filter name the model lacks. Informational; the
  models are a curated subset of the API's fields.
"""

import asyncio
import sys

from bibliofabric.openaire import (
    DataSourcesFilters,
    DataSourcesResource,
    OpenAireClient,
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

ENDPOINTS = [
    ("research-products", ResearchProductsFilters, ResearchProductsResource),
    ("projects", ProjectsFilters, ProjectsResource),
    ("organizations", OrganizationsFilters, OrganizationsResource),
    # The URL path is "datasources"; the client property is data_sources.
    ("datasources", DataSourcesFilters, DataSourcesResource),
    ("persons", PersonsFilters, PersonsResource),
]


def _model_filter_names(model: type[GraphFilters]) -> set[str]:
    """The wire names the model sends: aliases, or field names without one."""
    return {spec.alias or name for name, spec in model.model_fields.items()}


async def main() -> int:
    unknown_somewhere = False
    async with OpenAireClient() as client:
        for endpoint, filters_model, resource in ENDPOINTS:
            response = await client.request(
                "GET", f"v4/{endpoint}", params={"filter": "help"}
            )
            response.raise_for_status()
            live = response.json()["help"]
            live_filters = {entry["field"] for entry in live["filter"]["fields"]}
            live_sorts = set(live["sort"]["fields"])
            model_filters = _model_filter_names(filters_model)
            model_sorts = {_sort_wire_field(name) for name in resource.sort_fields}
            unknown = sorted(
                (model_filters - live_filters) | (model_sorts - live_sorts)
            )
            unmodelled = sorted(live_filters - model_filters)
            unsortable = sorted(live_sorts - model_sorts)
            unknown_somewhere = unknown_somewhere or bool(unknown)
            print(
                f"v4/{endpoint}: {len(model_filters)} modelled filter names, "
                f"{len(model_sorts)} modelled sort names"
            )
            for name in unknown:
                print(f"  UNKNOWN to the API: {name}")
            for name in unmodelled:
                print(f"  not modelled: {name}")
            for name in unsortable:
                print(f"  not a modelled sort: {name}")
    return 1 if unknown_somewhere else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
