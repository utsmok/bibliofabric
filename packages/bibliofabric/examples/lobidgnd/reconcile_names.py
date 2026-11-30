"""Match names against the GND with the reconciliation service.

Run: uv run python packages/bibliofabric/examples/lobidgnd/reconcile_names.py
"""

import asyncio

from bibliofabric.lobidgnd import LobidGndClient, ReconcileQuery

NAMES = ["Goethe", "Scholl, Geschwister", "London"]


async def main() -> None:
    async with LobidGndClient() as client:
        manifest = await client.reconcile.manifest()
        print(manifest.name, "types:", [t.id for t in manifest.default_types])

        queries = {
            f"q{i}": ReconcileQuery(query=name, limit=3) for i, name in enumerate(NAMES)
        }
        response = await client.reconcile.query(queries)
        for i, name in enumerate(NAMES):
            key = f"q{i}"
            best = response.candidates(key)
            top = best[0] if best else None
            if top is not None:
                print(
                    name,
                    "->",
                    top.id,
                    top.name,
                    f"score={top.score:.2f}",
                    "types:",
                    [t.id for t in top.type],
                )


if __name__ == "__main__":
    asyncio.run(main())
