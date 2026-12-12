---
title: "NSSD upstream quirks"
---

# NSSD upstream quirks

The portal publishes no API contract. Every fact on this page comes from
probing the live endpoint on 12 December 2026 and from reading the source
adapter of PaperSeek, which searches the same endpoint.

## The endpoint

- One route serves literature: `POST
  https://www.ncpssd.cn/searchHandler/search`. The body is
  `application/x-www-form-urlencoded` with the fields `search`
  (expression), `pageNum` (1-based), and `pageSize`. `sort` is optional;
  the endpoint answers a valid zero-row envelope when it carries an
  unknown value, so the client never sends it.
- The answer is `{"result": true, "code": 200, "succee": true, "data":
  {"total", "rows", "pages", "currentPage"}}`. `currentPage` stayed `0`
  in every observed answer, including for page 2.

## Queries

- The `search` field needs NSSD's field-coded expression language. A bare
  word such as `数字治理` answers `total: 0` with HTTP 200; only terms
  written as `IKTE="…"` (title), `IKST="…"` (subject terms), or
  `IKSE="…"` (abstract) match. `search_expression` codes every term for
  all three fields, because a term's words split across title and subject
  fields would otherwise be missed.
- Operators are the uppercase words `AND`, `OR`, `NOT`; parentheses group.
  Quotation marks may be straight or full-width ( `"…"`, `“…”` ).
- A `pageSize` of 200 was honored in full (200 rows returned). NSSD
  documents no maximum; the client caps at the verified 200.
- An unknown `sort` value does not error: it answers a valid envelope with
  `total: 0`. Silent-empty answers are why the client refuses `sort=`
  instead of guessing values.

## Records

- A row carries about one hundred keys. The `ik_*` keys are search-
  highlight copies of `title`, `creator`, `subject`, and so on, with
  matched terms wrapped in `<font color='red'>` tags; the model leaves
  them in `model_extra`.
- `creator` is one string: authors separated by `;` or `,`, each followed
  by a bracketed affiliation (`姜孟琦[1]`). The `authors` property strips
  the brackets and deduplicates.
- `subject` is one semicolon-joined string. The `subject_auto` list holds
  the same terms per indexer and can carry several semicolon-joined terms
  per entry.
- 集刊 (collected-journal) rows carry an ISBN in the `issn` slot. The
  export adapter keeps it as an ISBN and leaves the ISSN unset when the
  two match.
- `type` values are Chinese labels (`中文期刊文章`, `外文期刊文章`, and
  others for theses, conferences, and ancient books). The export adapter
  maps on the substring.
- Rows carry no citation counts, no references, and no ORCID ids.

## Access

- No credentials, no CAPTCHA, no rate-limit headers. A plain HTTP client
  with any User-Agent reads the route; the browser headers that PaperSeek
  sends are not required.
- The copyright statement (版权声明) forbids continuous, systematic, or
  bulk downloading and commercial use, and requires attribution to
  国家哲学社会科学文献中心 when content is reused. Keep the pacing
  defaults.
