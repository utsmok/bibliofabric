"""The same walk with the generated sync client.

Run: uv run python packages/bibliofabric/examples/softwareheritage/sync_quickstart.py
"""

from bibliofabric.softwareheritage import (
    SoftwareHeritageSettings,
    SoftwareHeritageSyncClient,
)


def main() -> None:
    settings = SoftwareHeritageSettings(
        _env_file=None,
        max_requests_per_second=0.5,
        max_concurrency=1,
    )
    with SoftwareHeritageSyncClient(settings=settings) as client:
        for origin in client.origins.iterate(page_size=3, limit=3):
            print(origin.url)

        checks = client.known.check(
            ["swh:1:cnt:dcb2d732994e615aab0777bfe625bd1f07e486ac"]
        )
        for swhid, known in checks.items():
            print(swhid, "known" if known.known else "unknown")


if __name__ == "__main__":
    main()
