"""List the files of a Figshare article and download a small one.

Run: uv run python packages/bibliofabric/examples/figshare/files.py
"""

import asyncio
import tempfile
from pathlib import Path

from bibliofabric.figshare import FigshareClient

ARTICLE_ID = 35160265
MAX_DOWNLOAD_BYTES = 5_000_000


async def main() -> None:
    async with FigshareClient() as client:
        article = await client.articles.get(ARTICLE_ID)
        print(article.title)
        print("license:", article.license.name if article.license else None)

        files = await client.articles.files(ARTICLE_ID)
        for entry in files:
            print(entry.name, entry.size, entry.computed_md5)

        smallest = min(files, key=lambda entry: entry.size or 0)
        if smallest.size is not None and smallest.size <= MAX_DOWNLOAD_BYTES:
            assert smallest.id is not None and smallest.name is not None
            with tempfile.TemporaryDirectory() as tmp:
                dest = await client.articles.download_file(
                    smallest.id, Path(tmp) / smallest.name
                )
                print("downloaded", dest.name, dest.stat().st_size, "bytes")
        else:
            print("smallest file is", smallest.size, "bytes; skipped the download")

        versions = await client.articles.versions(ARTICLE_ID)
        print("versions:", [ref.version for ref in versions.results])


if __name__ == "__main__":
    asyncio.run(main())
