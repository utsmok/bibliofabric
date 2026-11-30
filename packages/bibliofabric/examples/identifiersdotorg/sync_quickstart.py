"""The same calls as quickstart.py, without an event loop.

Run: uv run python packages/bibliofabric/examples/identifiersdotorg/sync_quickstart.py
"""

import tempfile
from pathlib import Path

from bibliofabric.identifiersdotorg import (
    IdentifiersDotOrgSyncClient,
    iter_resolver_dataset,
)


def main() -> None:
    with IdentifiersDotOrgSyncClient() as client:
        resolved = client.resolve("CHEBI:15377")
        print(len(resolved), "resources resolve CHEBI:15377; the best is")
        print(" ", resolved[0].description)

        namespace = client.namespaces.by_prefix("taxonomy")
        print("taxonomy namespace:", namespace.mir_id, namespace.pattern)

        location = client.locations.get("GB")
        print("location GB:", location.country_name)

        with tempfile.TemporaryDirectory() as workdir:
            path = client.download_resolver_dataset(Path(workdir) / "dataset.json")
            datasets = list(iter_resolver_dataset(path))
            print("snapshot:", len(datasets), "namespaces")


if __name__ == "__main__":
    main()
