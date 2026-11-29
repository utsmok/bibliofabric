"""The sync twin: handle record, resolver redirect, and redirect targets.

Run: uv run python packages/bibliofabric/examples/doi/sync_quickstart.py
"""

from bibliofabric.doi import DoiSyncClient


def main() -> None:
    with DoiSyncClient() as client:
        record = client.handle("10.1038/nature12373")
        print("handle", record.handle, "response_code", record.response_code)
        for value in record.values:
            print(" ", value.index, value.type, value.data.format)

        # resolve() turns redirects off, so the 302 stays visible.
        response = client.resolve("10.1038/nature12373")
        print("resolve:", response.status_code, response.headers["location"])

        for location in client.locations("10.1038/nature12373"):
            print("target:", location.mode, location.href)


if __name__ == "__main__":
    main()
