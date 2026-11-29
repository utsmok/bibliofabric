"""Fetch the JATS full text of an open access article with the sync client.

Run: uv run python packages/bibliofabric/examples/europepmc/fulltext_sync.py
"""

import re

from bibliofabric.europepmc import EuropePmcSyncClient
from bibliofabric.exceptions import NotFoundError

OA_PMCID = "PMC13810549"  # XML routes take the bare accession (no source).


def article_title(xml: str) -> str | None:
    """Return the JATS front-matter title of a document, if present."""
    match = re.search(r"<article-title>(.*?)</article-title>", xml, re.DOTALL)
    if match is None:
        return None
    return re.sub(r"\s+", " ", match.group(1)).strip()


def main() -> None:
    with EuropePmcSyncClient() as client:
        # Only open access articles have full text XML; the route answers
        # 404 for anything else and the client raises NotFoundError.
        document = client.articles.full_text_xml(OA_PMCID)
        xml = document.xml
        print(f"fetched {len(xml)} characters of JATS XML for {OA_PMCID}")
        title = article_title(xml)
        if title:
            print("title:", title)

        # Not every article has full text: the API answers 404 for a miss.
        try:
            client.articles.full_text_xml("PMC:PMC0000000")
        except NotFoundError as error:
            print("expected miss:", error)


if __name__ == "__main__":
    main()
