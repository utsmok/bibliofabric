"""The generated sync twin of the NIH RePORTER client.

``NihReporterSyncClient`` is generated from the async client and exposes the
same methods; it never starts an event loop.

Run: uv run python packages/bibliofabric/examples/nihreporter/projects_sync.py
"""

from bibliofabric.nihreporter import NihReporterSyncClient, ProjectFilters


def main() -> None:
    with NihReporterSyncClient() as client:
        page = client.projects.search(
            filters=ProjectFilters(fiscal_years=[2024], org_names=["JOHNS"]),
            page_size=5,
        )
        print(f"{page.total} Johns organizations in fiscal year 2024")
        for project in page:
            pis = ", ".join(
                pi.full_name or "" for pi in project.principal_investigators
            )
            print(" ", project.project_num, pis)

        for project in client.projects.iterate(
            filters=ProjectFilters(fiscal_years=[2024], org_states=["VT"]),
            page_size=500,
            limit=1500,
        ):
            print("iterated", project.appl_id)


if __name__ == "__main__":
    main()
