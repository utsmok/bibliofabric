"""Citing records and citation formats of one literature record.

Run: uv run python packages/bibliofabric/examples/inspirehep/citations.py
"""

import asyncio

from bibliofabric.inspirehep import InspireHepClient


async def main() -> None:
    async with InspireHepClient() as client:
        page = await client.literature.citations(451647, page=1, page_size=5)
        print(page.total, "citing records; first on the page:")
        for summary in page.results:
            print(" ", summary.control_number, summary.title)

        count = 0
        async for _summary in client.literature.iterate_citations(451647, limit=10):
            count += 1
        print("iterated", count, "citation summaries")

        for output_format in ("bibtex", "latex-eu", "cv"):
            text = await client.literature.formatted(
                451647, output_format=output_format
            )
            print(output_format, "->", text.splitlines()[0][:60])


if __name__ == "__main__":
    asyncio.run(main())
