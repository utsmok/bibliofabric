---
title: OpenAPC upstream quirks
---

# Upstream quirks

Observed on the live Zenodo API and release archives of
`OpenAPC/openapc-de` on 2026-12-09 (release v5.17.2-1-0, record 25017716).

## The data lives on Zenodo, not on the GitHub `master` branch

The harvests that read the `master` branch see upstream commits the moment
they land; the releases are cut on a slower rhythm (several per week; 970
release versions existed by 2026-12-09). A release can therefore differ
from `master`. The five harvest CSVs carry identical file names, paths, and
column headers in both sources as of 2026-12-09 (18 columns in
`apc_de.csv`, 21 in `transformative_agreements/transformative_agreements.csv`,
9 in `transformative_agreements/contracts.csv`, 9 in `additional_costs.csv`,
and 13 in `bpc.csv`), but the row counts differ with the release lag.

## Every release is one zip

Each release record carries exactly one file: the repository snapshot as
`OpenAPC/openapc-de-<version>.zip` (~120 MB in v5.17.2-1-0). The snapshot
sits below a single top-level directory named after the release commit
(`OpenAPC-openapc-de-<commit>/`), so the CSV paths inside the archive are
one directory deeper than on the `master` branch. The client resolves the
five CSVs wherever the snapshot directory is named.

## Version strings are not stable identifiers

- Version tags look like `v5.17.2-1-0` (semver plus two counters) and a
  `-fixed` suffix appears after data corrections (`v5.16.1-0-0-fixed`).
- The same version string can be published twice: `v4.134.4-4-3` exists as
  records 14191274 and 14191203. An exact pin resolves to the newest of
  the duplicates, because the version pages sort newest first.
- Zenodo's record search rejects `version:` queries (HTTP 400, "Invalid
  query string syntax"), so pins always walk the `versions` route, the
  authoritative database-backed list.

## The `versions` route needs a version id

`GET /records/{concept id}/versions` answers 404; the route wants any
version id of the family. The client first follows the concept record's
redirect to the newest version and anchors the walk on it. Without a token
the route pages at 25 records per page, so a full walk over a pinned old
version can take a few dozen requests (970 releases = 39 pages).

## Archive cells are raw

OpenAPC writes missing values as the string `NA` and booleans as
`TRUE`/`FALSE`; euro amounts appear as `250.0` and `1800` in the same
column. The client yields the cells verbatim and coerces nothing. The
harvest owns the cleaning, so its behaviour cannot drift with a library
release.

## Dates

`publication_date` of a release record is the release date in ISO format
(`2026-12-09`); the record `created`/`modified` timestamps are Zenodo
timestamps with microseconds and a UTC offset.
