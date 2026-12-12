---
title: "Open Textbook Library upstream quirks"
---

# Upstream quirks

Behavior of the live Open Textbook Library API that shapes how the client
works, with the [OpenAPI document](https://open.umn.edu/opentextbooks/api-docs/library.yml)
as the reference. Where a quirk affects `bibliofabric.opentextbooklibrary`,
the behavior of the client is noted.

## Route coverage

The OpenAPI document defines four read routes, and the client covers all of
them plus the MARC representation the document mentions in prose:

| Route | Covered by |
|---|---|
| `GET /textbooks.json` | `client.textbooks.search()`, `iterate()`, `count()`, `first()` |
| `GET /textbooks/{id}.json` | `client.textbooks.get()`, `exists()` |
| `GET /subjects.json` | `client.subjects.search()`, `iterate()` |
| `GET /subjects/{id}.json` | `client.textbooks.by_subject()` |
| MARC per title | `client.textbooks.marc()` |

The document also mentions CSV, RSS, and Atom representations of the same
endpoints. They work through extensions (`.csv`, `.rss`, `.atom`) and are
out of scope for the client; `GET /textbooks.csv` serves a flat export with
one row per textbook.

## Filters

- The `licenses` and `formats` filters repeat their key once per value
  (`licenses[]=Attribution&licenses[]=Attribution-ShareAlike`, OR within a
  key). A bare `licenses=Attribution` is silently ignored: the API answers
  200 with the unfiltered catalog (2055 records instead of 532). The
  scalar `formats=PDF` happens to work, but the client sends the `[]` form
  for both filters.
- An unknown query parameter (`bogus=1`) is ignored, not rejected: the API
  answers 200 with the unfiltered page.
- An unknown `collection_id` slug answers 404, and the body is the HTML
  error page of the reading site, not JSON. The core maps the status to
  `NotFoundError` and quotes the body in the message.
- `order_by` accepts `publication_date`, `rating`, and `copyright_year`
  with no direction suffix. `publication_date:desc` and an unknown field
  are silently ignored and the API falls back to its default order (record
  id, oldest first). The client forwards whatever `sort=` carries; a
  rejected value therefore looks like a normal page.
- `language` takes a three-letter ISO 639 code (`eng`) and works as a
  scalar parameter.
- `page=0` answers the same content as `page=1`. The client raises
  `ConfigurationError` for pages below 1.

## Paging

Pages hold exactly 10 records and there is no page-size parameter. A page
beyond the result set answers 200 with an empty `data` list and a `links.next`
URL that keeps counting (`page=99999` advertises `page=100000` as next), so
exhaustion is an empty page, not a missing link. The client stops
`iterate()` on the empty page, and earlier on `links.total_count` when it
has served that many records. Unknown slugs aside, the catalog pages
cleanly; records added mid-harvest can shift pages under a long walk.

## Representations and field drift from the OpenAPI document

| Spec says | Live API serves | Client field |
|---|---|---|
| `accessibility_summary` | `accessibility_statement` | `Textbook.accessibility_statement` |
| format entry field `format` | `type` | `TextbookFormat.type` |
| `TextbookSubject.textbooks_count` | `visible_textbooks_count` on textbook records | `TextbookSubject.visible_textbooks_count` |
| `textbook_reviews_count` is a string | an integer | `Textbook.textbook_reviews_count` (int) |
| `TextbookPublisher.year` is a string | an integer on some records, a string on others | `TextbookPublisher.year` (str, coerced) |

- Undocumented fields appear in records: `TextbookContributor.title` (on
  corporate contributors) and the URL slugs in subject `url` values. The
  models absorb unknown keys with `extra="allow"`.
- `Textbook.rating` is the average review rating as a decimal string
  (`"4.5"`), not a number.
- Review category ratings run 1 to 5, but `overall_rating` runs 5 to 10
  because the API stores it in half stars doubled: 7 means 3.5 stars.
- A corporate contributor sets `corporate` to `True` and carries its name
  split across `first_name` and `last_name`.
- `formats[].price` is `None` for free formats as well, and a format entry
  can carry `type: null`.

## MARC

- `GET /textbooks/{id}.marc` answers a plain-text rendering of the MARC 21
  record (content type `application/marc; charset=utf-8`): a `LEADER`
  line, then one line per field with indicators and `$a` subfields.
- `application/marcxml+xml` is not served, neither through `Accept` nor a
  `.marcxml` extension: both answer 406 with an empty HTML body.
- The `.json` extension pins the JSON representation; sending
  `Accept: application/marc` on `/textbooks/{id}.json` still answers JSON.
- A missing id answers 404 with `{"error": "Not Found"}`.
- `HEAD /textbooks/{id}.json` answers 200, so `exists()` needs no fallback.
