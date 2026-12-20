---
title: "OA Forward upstream quirks"
---

# Upstream quirks

Observed behavior of the live OA Forward Registry export. Checked 2026-12-20.

## The registry is one file, with no query routes

The registry publishes as a single Google Sheets CSV export. There is no API, no per-agreement route, and no server-side filter; every read downloads the whole file and filters locally. The export URL is pinned in `OAFORWARD_REGISTRY_URL`, and `fetch(url=...)` reads another URL when OA Forward moves the sheet.

## The export redirects before it answers

The CSV lives on `docs.google.com`, which answers the request with a redirect to a `googleusercontent.com` URL. `OaForwardSettings.follow_redirects` defaults to `True` for that reason; with redirects disabled the client would stop at the redirect.

## Dates are US-notation strings

`Start date` and `End date` carry values such as `1/1/2024` and `12/31/2026`, in the sheet's display format. The model keeps the strings and does not parse them; sort or parse them yourself if you need chronology.

## One cell can list many countries

`Country / Territory` holds a comma-joined list (`Albania, Georgia`) when one agreement covers several countries. The model keeps the cell as one string; split on `", "` to count countries. A live check on 2026-12-20 found 1,751 rows with one unique `Agreement ID` each, so the registry lists one row per agreement and does not repeat agreements per country.

## Blank rows and stray whitespace

The sheet contains blank separator rows; the parser skips any row whose cells are all empty. Header names and cell values are stripped of surrounding whitespace, and the parser reads the file as UTF-8 with or without a byte-order mark.

## The `Labeling` column is free text

`Labeling` carries phrases such as `ERS Journals Agreement` or `2024-2026 ACM Digital Library Tiered-Band Open Access Model`, not a fixed vocabulary. Treat it as a display name.
