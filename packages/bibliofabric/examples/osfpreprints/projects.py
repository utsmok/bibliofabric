"""Print the files of one public OSF project and its child nodes.

`client.projects` reads a project (an API node) through its GUID, however
the GUID is spelled, and walks the project's osfstorage through folders
and through the storage of its components.

Run: uv run python packages/bibliofabric/examples/osfpreprints/projects.py
"""

import asyncio

from bibliofabric.osfpreprints import OsfPreprintsClient, osf_guid

#: Reproducibility Project: Psychology, 49 components.
PROJECT = "https://osf.io/ezcuj/"


async def main() -> None:
    async with OsfPreprintsClient() as client:
        guid = osf_guid(PROJECT)
        print("GUID:", guid, "| from the DOI:", osf_guid("doi:10.17605/OSF.IO/EZCUJ"))

        # The DOI spelling and the URL spelling name the same node.
        project = await client.projects.get("doi:10.17605/OSF.IO/EZCUJ")
        print(f"{project.id}: {project.title} (category {project.category})")
        print("landing page:", project.html_url, "| root:", project.root_id)

        # 49 components would cost one listing each; the cap keeps the
        # script under ten requests and walks the first components only.
        files = await client.projects.files(PROJECT, max_nodes=6)
        print(f"{len(files)} files in the project and its first components:")
        for record in files:
            print(f"  {record.materialized_path}  ({record.size} bytes)")


if __name__ == "__main__":
    asyncio.run(main())
