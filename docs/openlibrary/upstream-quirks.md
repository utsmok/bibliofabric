---
title: "Open Library upstream quirks"
---

# Upstream quirks

Behavior of the live Open Library API that shapes how the client works, with
the [developer documentation](https://openlibrary.org/developers/api) as the
reference. Where a quirk affects bibliofabric.openlibrary, the behavior of
the client is noted.

## Rate limits and identification

Open Library answers 1 request per second for requests without a descriptive
`User-Agent` and 3 per second for requests whose `User-Agent` names the
application and a contact address. The client always sends a descriptive
`User-Agent` (package name, version, and homepage, plus `mailto=` when set)
but paces itself to the 1 per second tier; raise
`OPENLIBRARY_MAX_REQUESTS_PER_SECOND` only after setting a `mailto`. The
usage guidelines also ask callers not to harvest the API in bulk and to
cache responses; bulk data belongs in the monthly dumps.

The covers service is a separate host (`covers.openlibrary.org`) with its
own limits, and the client paces it in its own rate class (0.5 requests per
second by default).

## Redirects instead of records

The `/isbn/{isbn}.json` route does not answer with a record; it redirects to
the edition record `/books/{olid}.json`. bibliofabric.openlibrary follows
redirects by default for this reason, so `client.books.get("9780451524935")`
returns the `Edition` of the target record. The same redirect chain also
maps a 10-digit ISBN to its 13-digit spelling along the way.

An unknown ISBN answers 404 with a full HTML error page rather than a JSON
body; the client maps the status code to `NotFoundError` either way.

## Envelopes differ per route family

Search answers wrap records in `docs` with the total in `numFound` (the same
number repeats as `num_found`), while the list routes
(`/works/{id}/editions.json`, `/authors/{id}/works.json`) wrap records in
`entries` with the total in `size`, and single routes return the record
without an envelope. One unwrapper reads all three shapes, so `Page.total`
is populated on both search and list calls.

## The author-works route rejects `offset`

`/works/{id}/editions.json` pages with `page` (and accepts `offset`), but
`/authors/{id}/works.json` answers an HTML 500 page when asked for
`offset`. The client pages both routes with `page` and `limit` only.

## Unknown subjects answer 200

`/subjects/{name}.json` always answers 200. A name Open Library does not
know carries an empty `works` list and `work_count` 0, so a typo returns a
valid-looking `Subject` instead of an error. Check `work_count` or
`works` after `client.subjects.get(name)`.

## Record bodies vary more than the docs admit

| Field | Observed shapes |
|---|---|
| `description`, `notes`, `bio`, `first_sentence` | a plain string or `{"type": "/type/text", "value": "…"}`; the `SafeText` type flattens both to the string |
| `type` | `{"key": "/type/work"}` on records, a bare string (`"author"`) in search documents; `TypeRef` accepts both |
| edition `authors` | `[{"key": "/authors/…"}]`, sometimes with names beside the keys |
| `languages` | `[{"key": "/languages/eng"}]` on records, bare codes elsewhere; `KeyList` accepts both |
| `literary_forms`, `genres` | key objects (`{"key": "/tags/…"}`) or strings |
| edition `local_id` | a dict of id schemes or a plain list of URNs; kept raw through `extra="allow"` |
| `ratings_sortable` | a float, despite the name suggesting a string |

Search documents carry a different field vocabulary (`author_key`,
`ebook_access`, `ia`) than the record routes, and both validate into one
model per resource, so a missing field is `None`, never a failure.

## Search rejects nothing silently

Unlike several APIs in this package, `/search.json` ignores unknown query
parameters instead of rejecting them. A misspelled filter in
`WorkFilters` (or an `extra="allow"` key) travels to the API and matches
nothing, so check `page.total` after adding a new filter key.
