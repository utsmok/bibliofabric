---
title: "Crossref: Retraction Watch data"
---

# Retraction Watch data

`client.retraction_watch` reads the [Retraction Watch database](https://retractionwatch.com) that Crossref publishes as one CSV file, refreshed daily. The loader complements the retraction helpers on `Work`: the REST API tells you that a DOI was retracted, while the CSV carries the reasons and the nature of each notice.

## Where the data lives

The canonical source is the raw file on the `main` branch of the [`crossref/retraction-watch-data`](https://gitlab.com/crossref/retraction-watch-data) repository on GitLab. Crossref maintains that repository, every daily refresh is a commit, and the file downloads over a stable raw URL. The `bibliofabric.crossref` constant `RETRACTION_WATCH_CSV_URL` holds it.

Crossref also serves the same export through its labs service (`RETRACTION_WATCH_LABS_URL`, `https://api.labs.crossref.org/data/retractionwatch`). On 12 December 2026 both URLs returned byte-identical content except for line endings: the labs copy uses CRLF, the GitLab copy uses LF, and both parsed to the same 74,601 rows. Treat the labs URL as a mirror, and pass `url=` if you prefer it.

The download shares the client's connection pool, retries, and timeouts. Crossref rate-limit headers do not apply, because the file does not come from the REST API. One detail to expect: the client's `mailto` credential rides along as a query parameter on the file request, so GitLab sees your contact address. The framework already drops credentials if the host redirects elsewhere.

## Reading the CSV

`download()` streams the file to a local path. The body lands through a temporary file, so an interrupted download never leaves a partial file behind.

```python
from bibliofabric.crossref import CrossrefClient

async with CrossrefClient() as client:
    path = await client.retraction_watch.download("retraction_watch.csv")
```

`iter_rows()` streams the download and yields one `RetractionWatchRecord` per row without holding the whole file in memory. The file is about 68 MB with more than 74,000 rows, so iterate rather than collect when you can.

```python
from bibliofabric.crossref import CrossrefClient

async with CrossrefClient() as client:
    async for record in client.retraction_watch.iter_rows():
        if record.retraction_nature == "Retraction" and record.paywalled:
            print(record.record_id, record.retraction_doi, record.reasons)
```

To read a file you already have, use the pure parser `parse_retraction_watch(path)`, which needs no client and reads the file block by block. `iter_retraction_watch_rows(data)` accepts CSV text, bytes, or pieces of text, and `RetractionWatchCsvReader` feeds incrementally. All three raise `ValidationError` when the header is missing or the column layout changed upstream.

To ask "which notices exist for this paper?", group the records once with `group_retractions_by_doi(records)`. It returns a dict keyed by the original paper's DOI; a paper with several notices maps to them in file order, and the rows without an original DOI land under the `None` key, so nothing drops.

```python
import asyncio

from bibliofabric.crossref import CrossrefClient, group_retractions_by_doi


async def main() -> None:
    async with CrossrefClient() as client:
        records = [record async for record in client.retraction_watch.iter_rows()]
    notices_by_doi = group_retractions_by_doi(records)
    print(len(notices_by_doi))


asyncio.run(main())
```

## Fields

Each CSV column maps to one model field. Columns that hold semicolon-separated lists (`Subject`, `Institution`, `Author`, `URLS`, `ArticleType`) arrive as lists, and `Reason` arrives as the list `reasons`.

| CSV column | Field | Mapping |
|---|---|---|
| `Record ID` | `record_id` | Text as exported |
| `Title` | `title` | Stripped; empty cells become `None` |
| `Subject` | `subjects` | Split on `;`, empty parts dropped |
| `Institution` | `institutions` | Split on `;`, empty parts dropped |
| `Journal` | `journal` | Stripped; empty cells become `None` |
| `Publisher` | `publisher` | Stripped; empty cells become `None` |
| `Country` | `country` | Stripped; empty cells become `None` |
| `Author` | `authors` | Split on `;`, empty parts dropped |
| `URLS` | `urls` | Split on `;`, empty parts dropped |
| `ArticleType` | `article_types` | Split on `;`, empty parts dropped |
| `RetractionDate` | `retraction_date` | Text as exported (`m/d/yyyy 0:00`) |
| `RetractionDOI` | `retraction_doi` | Normalized to the bare lower-case DOI |
| `RetractionPubMedID` | `retraction_pubmed_id` | `0` and empty cells become `None` |
| `OriginalPaperDate` | `original_paper_date` | Text as exported (`m/d/yyyy 0:00`) |
| `OriginalPaperDOI` | `original_paper_doi` | Normalized to the bare lower-case DOI |
| `OriginalPaperPubMedID` | `original_paper_pubmed_id` | `0` and empty cells become `None` |
| `RetractionNature` | `retraction_nature` | One of `Retraction`, `Correction`, `Expression of concern`, `Reinstatement` |
| `Reason` | `reasons` | Split on `;`, empty parts dropped, each part's leading `+` stripped |
| `Paywalled` | `paywalled` | `Yes` and `No` map to `True` and `False`; `Unknown` and empty cells map to `None` |
| `Notes` | `notes` | Stripped; empty cells become `None` |

The date fields keep the exported text, because the export spells its date format nowhere and parsing it here would guess. The `reasons` values are Retraction Watch's own vocabulary, and older rows prefixed parts with `+` or `-`; the parser strips only the `+`.

## How the CSV differs from the REST API

The REST API reports retractions through the `update-to` and `updated-by` lists on a work. Each entry names the notice DOI, the update `type` (`retraction`, `correction`, and others), the `source` (`publisher` or `retraction-watch`), and the update date. Entries with `source: retraction-watch` carry the Retraction Watch database id in `record-id`, which matches `record_id` on a CSV row, so you can join the two views.

The CSV adds what the REST API does not carry: the `Reason` list in Retraction Watch's own vocabulary, the `RetractionNature` value that separates retractions from corrections, expressions of concern, and reinstatements, the paywall flag, and the original paper's publication date. The REST API keeps the full list of updating notices per DOI, which the CSV rows do not link in that direction, so use both when you need the notice DOIs and the reasons.

Do not rely on OpenAlex's `is_retracted` flag as a substitute. OpenAlex sets it from multiple sources, and it also flags documents that are only corrections (Hauschke 2025), so it overcounts relative to the Retraction Watch notion of a retraction. A 2024 comparison of seven databases found that they disagree on which papers count as retracted; when the distinction matters, check the notice itself in the Crossref record or the CSV.
