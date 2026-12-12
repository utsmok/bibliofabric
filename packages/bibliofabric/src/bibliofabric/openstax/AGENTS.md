# OpenStax client notes

The `openstax` client wraps the public Wagtail CMS API at
`https://openstax.org/apps/cms/api/v2`. It needs no credentials.

## Layout

- `_async/client.py` and `_async/resources.py` are the single source of
  truth; run `uv run python scripts/unasync.py` to regenerate `_sync/`.
- `config.py`, `dialect.py`, `unwrapper.py`, `filters.py`, `models/`,
  `export.py` are pure modules.
- The `books` resource reads the `?type=books.Book` listing (limit and
  offset paging, `search`, `order`, comma-separated `fields` selection)
  and single pages at `/pages/{id}/`. `by_slug` reads the listing with a
  `slug` filter, because the CMS has no slug lookup route.
- `export.py` registers an `as_record` adapter that maps `Book` onto
  `ExportRecord` (type `book`, ISBN-13s, license, locale as language,
  slug as source id).

## API quirks

- Upstream validation failures answer HTTP 200 with a body such as
  `{"message": "type doesn't exist"}` and no `items` key; the unwrapper
  raises `APIError` with that message instead of returning an empty page.
- The default page size is 20; `limit` is honored but not capped strictly
  (a `limit` above the total returns the whole result). The dialect caps
  page size at 200.
- Subjects are not a page type (`?type=books.BookSubjects` answers "type
  doesn't exist"). They ride on the book record in `book_subjects`,
  `k12book_subjects`, and `book_categories`.
- Filters verified against the live API: `slug`, `publish_date`,
  `book_state`, `is_ap`, `locale`. An unknown filter field answers the
  HTTP 200 `message` shape above.
- There is no route that returns many pages by one id (`?id=1,2,3`
  returns no records), so `batch_get` is disabled and `get` takes one
  numeric id at a time.
- The exercises API (`exercises.openstax.org`) needs OAuth and is out of
  scope.
