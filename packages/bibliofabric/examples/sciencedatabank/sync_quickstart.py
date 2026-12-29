"""The generated sync twin of quickstart.py, plus one verified download.

``ScienceDataBankSyncClient`` is generated from the async client and exposes
the same methods. Neither scidb.cn nor DataCite needs credentials.

Run: uv run python packages/bibliofabric/examples/sciencedatabank/sync_quickstart.py
"""

import tempfile
from pathlib import Path

from bibliofabric.sciencedatabank import ScienceDataBankSyncClient

DOI = "10.57760/sciencedb.01gqh"
SMALL = 1_000_000  # bytes; the example downloads only a small file


def main() -> None:
    with ScienceDataBankSyncClient() as client:
        header = client.datasets.resolve(DOI)
        print(header.doi, "version", header.version, "dataSetId", header.dataset_id)
        dataset_id = header.dataset_id
        assert dataset_id is not None

        # Without a version, the last version that lists files is read.
        entries = client.datasets.files(dataset_id)
        print(" entries:", len(entries))
        for entry in entries:
            print("  ", entry.path, entry.size, entry.checksum)

        # A download checks the md5 the listing declares.
        small = next(
            entry
            for entry in entries
            if entry.is_file and entry.size is not None and entry.size < SMALL
        )
        if small is not None:
            with tempfile.TemporaryDirectory() as tmp:
                path = client.datasets.download(small, Path(tmp) / small.name)
                print(" downloaded", path.name, path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
