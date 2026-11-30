"""Search NIH RePORTER projects and publications, and batch by id.

The NIH RePORTER API v2 serves public domain data and needs no credentials.
The client paces itself at the recommended one request per second.

Run: uv run python packages/bibliofabric/examples/nihreporter/quickstart.py
"""

import asyncio

from bibliofabric.nihreporter import NihReporterClient, ProjectFilters


async def main() -> None:
    async with NihReporterClient() as client:
        page = await client.projects.search(
            filters=ProjectFilters(
                fiscal_years=[2023],
                org_states=["VT"],
                advanced_text_search={
                    "operator": "and",
                    "search_field": "projecttitle",
                    "search_text": "brain",
                },
            ),
            sort="appl_id:desc",
            page_size=5,
        )
        print(f"{page.total} Vermont projects from 2023 mention 'brain'")
        for project in page:
            org = project.organization.org_name if project.organization else None
            print(" ", project.appl_id, org, "-", (project.project_title or "")[:60])

        count = await client.projects.count(
            filters=ProjectFilters(fiscal_years=[2023], activity_codes=["R35"])
        )
        print(f"{count} active R35 awards in fiscal year 2023")

        pubs = await client.publications.search(
            filters={"core_project_nums": ["UG1HD078437"]}, page_size=5
        )
        print(f"{pubs.total} publications of UG1HD078437")
        for publication in pubs:
            print(" ", publication.pmid, publication.appl_id)

        batch = await client.projects.batch_get(
            [str(project.appl_id) for project in page][:3], field="appl_id"
        )
        print("batched:", sorted(batch))


if __name__ == "__main__":
    asyncio.run(main())
