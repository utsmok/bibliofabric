"""Compute citation metrics for a small bibcode list.

Run: uv run python packages/bibliofabric/examples/nasads/metrics.py

Reads the token from NASADS_API_TOKEN (a .env file works). Get one at
https://ui.adsabs.harvard.edu/user/settings/token.
"""

import asyncio

from bibliofabric.nasads import NasAdsClient

BIBCODES = ["2003ApJS..148..175S", "2007ApJS..170..377S"]


async def main() -> None:
    async with NasAdsClient() as client:
        # Everything: basic stats, citation stats, indicators, histograms,
        # and the time series of the indicators.
        metrics = await client.metrics.compute(BIBCODES)
        if metrics.basic_stats and metrics.citation_stats and metrics.indicators:
            print(f"papers: {metrics.basic_stats.number_of_papers}")
            print(f"citations: {metrics.citation_stats.total_number_of_citations}")
            print(f"h-index: {metrics.indicators.h}, g-index: {metrics.indicators.g}")

        # One bibcode through the GET route: no indicators, no time series.
        single = await client.metrics.get(BIBCODES[0])
        if single.citation_stats:
            print(
                f"{BIBCODES[0]}: "
                f"{single.citation_stats.total_number_of_citations} citations"
            )

        # Only the basic stats and the publication histogram.
        selected = await client.metrics.compute(
            BIBCODES, types=["basic", "histograms"], histograms=["publications"]
        )
        if selected.histograms:
            print(selected.histograms.publications["refereed publications"])


if __name__ == "__main__":
    asyncio.run(main())
