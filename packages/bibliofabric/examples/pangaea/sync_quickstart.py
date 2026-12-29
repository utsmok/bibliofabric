"""The generated sync twin: citations and two downloads.

PANGAEA needs no credentials; a moratorium dataset of your own needs
PANGAEA_TOKEN.

Run: uv run python packages/bibliofabric/examples/pangaea/sync_quickstart.py
"""

import tempfile
from pathlib import Path

from bibliofabric.pangaea import PangaeaSyncClient, downloadable_renditions

LEAF = "962980"  # a bare PANGAEA number works too
SERIES = "10.1594/PANGAEA.910198"


def main() -> None:
    with PangaeaSyncClient() as client:
        print(client.datasets.citation(LEAF, output_format="text"))
        print(client.datasets.citation(LEAF, output_format="bibtex").splitlines()[0])

        # A table downloads as tab-separated text with a metadata header.
        with tempfile.TemporaryDirectory() as tmp:
            table = client.datasets.download(
                LEAF, "text/tab-separated-values", Path(tmp) / "data.tab"
            )
            print(" table:", table.name, table.stat().st_size, "bytes")

            # A publication series downloads as one zip of its members.
            series = client.datasets.get(SERIES)
            renditions = downloadable_renditions(series)
            print(
                " series:",
                series.name,
                "| renditions:",
                [r.encoding_format for r in renditions],
            )
            archive = client.datasets.download(
                series, renditions[0], Path(tmp) / "series.zip"
            )
            print(" zip:", archive.name, archive.stat().st_size, "bytes")

        # The search index in the sync twin.
        for hit in client.metadata.search(query="foraminifera", page_size=3):
            print(" hit:", hit.id, hit.doi, "|", hit.title)


if __name__ == "__main__":
    main()
