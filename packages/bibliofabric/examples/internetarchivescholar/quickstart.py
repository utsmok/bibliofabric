"""Find an archived copy of a paper through Internet Archive Scholar.

The API needs no credentials. The script reads the release behind a DOI,
its work, journal, and files, asks for the archived copy of the file, shows
the two misses, and downloads the copy into a temporary directory.

Run: uv run python packages/bibliofabric/examples/internetarchivescholar/quickstart.py
"""

import asyncio
import tempfile
from pathlib import Path

from bibliofabric.internetarchivescholar import (
    InternetArchiveScholarClient,
    NoFulltextError,
    ReleaseNotFoundError,
)

DOI = "10.1371/journal.pone.0000308"
KNOWN_WITHOUT_COPY = "10.1016/j.cell.2024.01.001"
UNKNOWN = "10.1021/acs.jmedchem.4c00001"


async def main() -> None:
    async with InternetArchiveScholarClient() as client:
        release = await client.releases.by_doi(DOI.upper())
        assert release.id is not None
        print(f"{release.title} ({release.release_year}), {release.license_slug}")
        print("identifiers:", release.doi, release.pmid, release.pmcid)
        print("authors:", ", ".join(c.raw_name or "" for c in release.contribs[:3]))
        print("references:", len(release.refs))

        work = await client.releases.work(release.id)
        versions = await client.works.releases(work.id or "")
        print(f"work {work.id}: {versions.total} release(s)")

        container = await client.releases.container(release.id)
        print(f"journal: {container.name} (ISSN-L {container.issnl})")

        files = await client.releases.files(release.id, page_size=5)
        print(f"{files.total} file(s), {len(files)} on the page")
        for file in files:
            print(
                f"  {file.mimetype}, {file.size_bytes} bytes, captures: {len(file.capture_urls)}"
            )

        # The same release answers under its PMID, so the DOI alone is enough;
        # the PMID is the second question when the DOI names no release.
        capture = await client.releases.fulltext(doi=DOI, pmid=release.pmid)
        print(f"archived copy: {capture.capture_url}")
        print(f"  captured {capture.captured_at}, original {capture.original_url}")

        try:
            await client.releases.fulltext(doi=KNOWN_WITHOUT_COPY)
        except NoFulltextError as error:
            print(f"known release without a copy: {error.message}")
        try:
            await client.releases.fulltext(doi=UNKNOWN)
        except ReleaseNotFoundError as error:
            print(f"unknown release: {error.message}")

        # The download waits in the wayback rate class (one request every
        # 8 seconds by default) and writes the archived bytes, not the viewer.
        with tempfile.TemporaryDirectory() as tmp:
            target = await client.releases.download_capture(
                capture.capture_url, Path(tmp) / "paper.pdf"
            )
            head = target.read_bytes()[:8]
            print(f"downloaded {target.stat().st_size} bytes, starts {head!r}")


if __name__ == "__main__":
    asyncio.run(main())
