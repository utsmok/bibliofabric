"""The generated sync twin of quickstart.py, plus one download.

``DspaceSyncClient`` is generated from the async client and exposes the same
methods. Set DSPACE_BASE_URL to the installation, for example
https://dspace.mit.edu.

Run: DSPACE_BASE_URL=https://dspace.mit.edu uv run python packages/bibliofabric/examples/dspace/sync_quickstart.py
"""

import hashlib
import os
import sys
import tempfile
from pathlib import Path

from bibliofabric.dspace import DspaceSyncClient

HANDLE = "1721.1/179826"


def main() -> None:
    if not os.environ.get("DSPACE_BASE_URL"):
        sys.exit(
            "Set DSPACE_BASE_URL to the installation, for example https://dspace.mit.edu."
        )

    with DspaceSyncClient() as client:
        item = client.items.find(f"https://hdl.handle.net/{HANDLE}")
        print(item.uuid, item.handle)

        files = client.items.files(item)
        for file in files:
            print(" ", file.name, file.size_bytes, "bytes")

        # The content route redirects to the file store; download follows it.
        smallest = min(files, key=lambda file: file.size_bytes or 0)
        with tempfile.TemporaryDirectory() as tmp:
            path = client.bitstreams.download(
                smallest, Path(tmp) / (smallest.name or "file")
            )
            with path.open("rb") as handle:
                digest = hashlib.file_digest(handle, "md5").hexdigest()
            print(" downloaded", path.name, path.stat().st_size, "bytes")
            print(
                " md5 matches the declared checksum:",
                digest == (smallest.checksum.value if smallest.checksum else None),
            )


if __name__ == "__main__":
    main()
