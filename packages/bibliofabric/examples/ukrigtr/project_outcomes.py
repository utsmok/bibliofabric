"""Read outcomes of a Gateway to Research project, typed and merged.

The GTR-2 API this script reads was retired by UKRI in December 2026 and
answers 410, so the run demonstrates `RetiredApiError`; the working surface
is `client.v3` (see v3_quickstart.py).

Run: uv run python packages/bibliofabric/examples/ukrigtr/project_outcomes.py
"""

import asyncio
import re

from bibliofabric.ukrigtr import UkriGtrClient

PROJECT_IN_HREF = re.compile(r"/projects/([0-9A-Fa-f-]{36})")


async def main() -> None:
    async with UkriGtrClient() as client:
        # Publications from the typed route.
        publications = await client.outcomes.publications.search(page_size=10)
        publication = publications.results[0]
        print(publication.title or publication.doi)
        print("publications in the index:", publications.total)

        # Publications link back to their projects; take the first project.
        project_id = next(
            (
                match.group(1)
                for link in (publication.links.link if publication.links else [])
                if link.href and (match := PROJECT_IN_HREF.search(str(link.href)))
            ),
            None,
        )
        assert project_id is not None
        print("project:", project_id)

        # The same route scoped to that project.
        on_project = await client.outcomes.publications.for_project(project_id).search(
            page_size=10
        )
        print("publications on this project:", on_project.total)

        # The merged route returns every outcome type in one envelope.
        merged = await client.outcomes.search(page_size=10)
        print("records in the merged stream page:", len(merged.results))
        for outcome in merged.results[:3]:
            print("outcome:", outcome.title or outcome.description)


if __name__ == "__main__":
    asyncio.run(main())
