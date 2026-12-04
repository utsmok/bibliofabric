---
title: "NASA ADS metrics"
---

# Metrics

The metrics service aggregates publications, citations, reads, downloads, and bibliometric indicators for a set of bibcodes. Every call returns a typed `MetricsResponse`; a section is `None` unless the request asked for its type. ADS meters the route like every other endpoint and reports its quota in the `X-RateLimit-*` headers.

## Verification status

This page was written from the published API documentation (the `Metrics_API_Python` notebook and the `metrics.yaml` OpenAPI service in the [adsabs-dev-api repository](https://github.com/adsabs/adsabs-dev-api)) without a live check, because no ADS token was available. Run `packages/bibliofabric/examples/nasads/metrics.py` against your own token to confirm the shapes.

## Compute metrics for a bibcode list

```python
import asyncio

from bibliofabric.nasads import NasAdsClient


async def main():
    async with NasAdsClient() as client:
        metrics = await client.metrics.compute(
            ["2003ApJS..148..175S", "2007ApJS..170..377S"]
        )
        if metrics.basic_stats and metrics.citation_stats:
            print(f"papers: {metrics.basic_stats.number_of_papers}")
            print(f"citations: {metrics.citation_stats.total_number_of_citations}")
        if metrics.indicators:
            print(f"h: {metrics.indicators.h}, g: {metrics.indicators.g}")


asyncio.run(main())
```

The POST body carries the `bibcodes` list and the optional `types` and `histograms` selections. Bibcodes the service cannot find land in `metrics.skipped_bibcodes`.

## The answer sections

| `types` value | Sections of the answer |
|---|---|
| `basic` | `basic_stats`, `basic_stats_refereed` |
| `citations` | `citation_stats`, `citation_stats_refereed` |
| `indicators` | `indicators`, `indicators_refereed` |
| `histograms` | `histograms` |
| `timeseries` | `time_series` |

Omitting `types` returns every section. The basic sections carry paper, read, and download counts with their medians, averages, and normalized values. The citation sections add self-citations, and `citation_stats.self_citations` lists the citing bibcodes. The indicators are `g`, `h`, `i10`, `i100`, `m`, `read10`, `riq`, and `tori`; each section pairs the all-papers values with the refereed-papers values.

Each histogram group (`publications`, `reads`, `downloads`, `citations`) maps histogram names to year-keyed values:

```python
selected = await client.metrics.compute(
    bibcodes, types=["histograms"], histograms=["citations"]
)
citations = selected.histograms.citations["refereed to refereed"]
print(citations["2008"])
```

## One bibcode

`metrics.get()` reads the GET route, which answers with the basic, citation, and histogram sections only:

```python
single = await client.metrics.get("2003ApJS..148..175S")
if single.citation_stats:
    print(single.citation_stats.number_of_citing_papers)
```

An unknown bibcode raises `NotFoundError`. The route takes no field selection; `metrics.get(bibcode, select=...)` raises `ConfigurationError`.

## Sync client

```python
from bibliofabric.nasads import NasAdsSyncClient

with NasAdsSyncClient() as client:
    metrics = client.metrics.compute(["2003ApJS..148..175S"])
    print(metrics.basic_stats.number_of_papers)
```

## Reference

The full method and model list lives in [reference](reference.md).
