"""The generated sync twin of quickstart.py, plus one verified download.

``PmcSyncClient`` is generated from the async client and exposes the same
methods. Neither host needs credentials.

Run: uv run python packages/bibliofabric/examples/pmc/sync_quickstart.py
"""

import tempfile
from pathlib import Path

from bibliofabric.pmc import PmcSyncClient

PMCID = "PMC1817752"


def main() -> None:
    with PmcSyncClient() as client:
        ids = client.articles.get(PMCID)
        print(ids.pmcid, ids.pmid, ids.doi)

        manifest = client.opendata.manifest(PMCID)
        print(manifest.versioned_pmcid, manifest.license_code)
        print(" pdf:", manifest.pdf_url)

        objects = client.opendata.objects(PMCID)
        print(" objects:", len(objects))
        for info in objects[:4]:
            print("  ", info.name, info.size, info.last_modified)

        # A manifest URL names the object and its md5; the download checks it.
        xml_url = manifest.xml_url
        if xml_url is not None:
            with tempfile.TemporaryDirectory() as tmp:
                path = client.opendata.download(xml_url, Path(tmp) / "article.xml")
                print(" downloaded", path.name, path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
