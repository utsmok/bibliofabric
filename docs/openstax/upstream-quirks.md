---
title: OpenStax upstream quirks
---

# OpenStax upstream quirks

Observed against the live CMS API while building the client, on 12
December 2026.

- Validation failures answer HTTP 200 with a body such as
  `{"message": "type doesn't exist"}` and no `items` key. The unwrapper
  raises `APIError` with that message instead of returning an empty page,
  so a throttled or rejected request never looks like zero results. The
  same shape answers a misspelled filter field.
- On both routes, the `fields` selection accepts only concrete book
  fields: `meta` and unknown names answer status 400 (`unknown fields:
  meta`). The answer carries the `meta` object either way, and the
  listing accepts `*` for the full record.
- The listing returns `id`, `meta`, and `title` only unless the request
  selects fields. To read the full records from the listing, pass
  `select=["*"]`.
- There is no route that returns many pages by one id: `?id=1,2,3`
  returns no records. `batch_get` is therefore disabled; call `get` per
  id.
- Sorting with `search` is restricted: `order=-publish_date` together
  with `search=chemistry` answers status 400 (`cannot order by
  'publish_date' while searching (field is not indexed)`). Without
  `search`, the same sort works.
- Subjects are not a page type. `?type=books.BookSubjects` answers the
  "type doesn't exist" body; subjects ride on the book record.
- A `limit` above the total returns the whole result set, and the default
  page size is 20.
- The exercises API (`exercises.openstax.org`, documented at
  `https://exercises.openstax.org/api/docs/v1.en`) needs OAuth and is out
  of scope for this client.
