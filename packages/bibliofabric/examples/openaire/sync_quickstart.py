"""The sync client: the same lookups without asyncio.

Run with `uv run python packages/bibliofabric/examples/openaire/sync_quickstart.py`.
Anonymous access works for read-only calls; set OPENAIRE_CLIENT_ID and
OPENAIRE_CLIENT_SECRET for the registered-service quota.
"""

from bibliofabric.openaire import OpenAireSyncClient, ResearchProductsFilters


def main() -> None:
    with OpenAireSyncClient() as client:
        # get() accepts internal OpenAIRE ids like 'doi_dedup___::<hash>'
        # and, for convenience, DOIs (bare or resolver URLs), which resolve
        # through the pids.value filter.
        record = client.research_products.get("https://doi.org/10.1038/nature12373")
        print(record.main_title, record.doi)

        page = client.research_products.search(
            ResearchProductsFilters(type="publication"),
            query="graph neural networks",
            page_size=5,
        )
        print(f"{page.total} matches")
        for result in page.results:
            print(result.id, result.main_title)

        count = 0
        for project in client.projects.iterate(limit=10):
            print(project.id, project.code or project.acronym)
            count += 1
        print(f"iterated {count} projects")


if __name__ == "__main__":
    main()
