---
title: "Thoth upstream quirks"
---

# Upstream quirks

Observed behavior of the live Thoth GraphQL API (`api.thoth.pub`) that its schema does not spell out. Checked 2026-12-20.

## Missing records answer a GraphQL error, not a null field

For an unknown DOI or an unknown Thoth UUID, the API answers HTTP 200 with `"data": null` and an `errors` entry:

```json
{"data": null, "errors": [{"message": "No record was found for the given ID.",
  "locations": [{"line": 1, "column": 21}], "path": ["workByDoi"]}]}
```

The client raises `APIError` for that answer, with the error list in the message. The typed lookup methods also handle the null field without errors (they raise `NotFoundError` there), but no live case produced it, so code that catches `NotFoundError` for a missing Thoth record will not run against the live API.

## Many works carry no DOI

Works in Thoth frequently have no DOI: in a live page of five books matching `filter="climate"`, only four carried one. `ThothWork.doi` is `str | None`, and a DOI-less record is a normal result, not an error. Call `get_by_doi()` only with a DOI the record publishes; the Thoth UUID from `work_id` works through `client.works.get()`.

## Titles are verbatim, punctuation included

`fullTitle` carries whatever the publisher entered, including titles that are only punctuation. The client does not clean the value.

## The book collection is a subset of works

`books` and `workByDoi`/`bookByDoi` read the books collection, and `works` reads every work; only the works resource has `get(work_id)`. In a live page of 25 books, the `workType` values were `MONOGRAPH` and `EDITED_BOOK`. Match a record's `work_type` before you assume a route.

## The `licenseIsOpen` filter is answered server-side

`search(license_is_open=True)` sends a `licenseIsOpen` variable, and Thoth applies its own open-license judgment; the returned `license` values were Creative Commons URLs in the live check. The client does not filter locally and cannot show why a record counts as open.

## Queries travel as POST with JSON

The client posts every query to `/graphql` as a JSON body with a `variables` object, and sends `Accept: application/json`. Errors in the query itself (syntax, unknown fields) come back as an `errors` list with `locations` and `path`, and raise `APIError` the same way a missing record does.
