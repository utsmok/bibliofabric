"""Check references and build a checked BibTeX entry.

The reference checker resolves each reference through the Crossref,
OpenAlex, and DOI clients, and reports per reference whether it verified,
which fields disagree, and how serious each disagreement is.

Run: uv run python packages/bibliofabric/examples/references/quickstart.py
"""

import asyncio

from bibliofabric.references import check_references, checked_bibtex

REFERENCES = [
    # A raw citation string; the checker parses it.
    "Kucsko, G., Maurer, P. C., & Yao, N. Y. (2013). Nanometre-scale "
    "thermometry in a living cell. Nature, 500, 54-58.",
    # A bare DOI.
    "10.7717/peerj.4375",
    # A wrong year on purpose; the checker labels the disagreement minor.
    "Piwowar, H., Priem, J. (2017). The state of OA: a large-scale analysis "
    "of the prevalence and impact of Open Access articles. PeerJ.",
]


async def main() -> None:
    for result in await check_references(REFERENCES):
        name = result.reference.doi or result.reference.title
        print(f"{name}: {result.status} ({result.label or result.status})")
        for discrepancy in result.discrepancies:
            print(
                f"  {discrepancy.field} [{discrepancy.severity}] "
                f"expected {discrepancy.expected!r}, found {discrepancy.found!r}"
            )
        if result.error is not None:
            print(f"  failed with: {result.error!r}")

    checked = await checked_bibtex("10.1038/nature12373")
    print(checked.bibtex)
    print("disputes:", checked.label or "none")


if __name__ == "__main__":
    asyncio.run(main())
