"""Resolve a curie, reverse a provider URL, and read the registry.

Run: uv run python packages/bibliofabric/examples/identifiersdotorg/quickstart.py
"""

import asyncio
import tempfile
from pathlib import Path

from bibliofabric.identifiersdotorg import (
    IdentifiersDotOrgClient,
    iter_resolver_dataset,
)


async def main() -> None:
    async with IdentifiersDotOrgClient() as client:
        resolved = await client.resolve("taxonomy:9606")
        print(len(resolved), "resources resolve taxonomy:9606; the best is")
        print(" ", resolved[0].description, resolved[0].compact_identifier_resolved_url)

        match = await client.reverse(
            "https://www.ebi.ac.uk/intact/interaction/EBI-2307691"
        )
        assert match is not None
        print("reverse resolution:", match.possible_idorg_curie)

        namespace = await client.namespaces.by_prefix("chebi")
        print("chebi namespace:", namespace.mir_id, namespace.pattern, namespace.name)
        print(
            "providers:",
            [r.provider_code for r in await client.resources.by_namespace(28)],
        )

        usage = await client.namespace_usage("4dn")
        print("4dn usage:", usage.nb_visits, "visits")

        # Download the full registry snapshot (about 2 MB) into a temporary
        # file and read it back as typed records.
        with tempfile.TemporaryDirectory() as workdir:
            path = await client.download_resolver_dataset(
                Path(workdir) / "dataset.json"
            )
            datasets = list(iter_resolver_dataset(path))
            print(
                "snapshot:",
                len(datasets),
                "namespaces; first:",
                datasets[0].prefix,
                len(datasets[0].resources),
                "resources",
            )


if __name__ == "__main__":
    asyncio.run(main())
