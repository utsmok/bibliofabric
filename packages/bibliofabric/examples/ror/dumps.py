"""List ROR data dumps on Zenodo without downloading them, using the sync client.

``RorSyncClient`` drives the same resources as ``RorClient`` in plain
synchronous code. The dump listing reads Zenodo metadata only; use
``client.dumps.download(dump, dest)`` when you actually want the zip.

Run: uv run python packages/bibliofabric/examples/ror/dumps.py
"""

from bibliofabric.ror import RorSyncClient


def main() -> None:
    with RorSyncClient() as client:
        latest = client.dumps.latest()
        print("latest:", latest.version, latest.doi, latest.publication_date)
        if latest.zip_file is not None:
            print("zip:", latest.zip_file.key, latest.zip_file.size, "bytes")

        for dump in client.dumps.releases(limit=3):
            print("release", dump.version, dump.publication_date, dump.doi)


if __name__ == "__main__":
    main()
