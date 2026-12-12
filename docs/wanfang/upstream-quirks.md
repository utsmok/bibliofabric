---
title: "Wanfang upstream quirks"
---

Verified against the live API on 2026-12-12 with keyless probes, the
published API reference (`github.com/wanfangdata/wfdata-open-skills`), and
the PaperSeek adapter against the same routes. The client was written
without a real AppKey, so everything behind the 401 wall rests on the
reference and PaperSeek.

## Transport

- Without a key, `POST https://api.wfdata.com/openwanfang/getQuery` and
  `getDoc` answer `401` with a JSON body
  `{"code":"APPKEY_MISSING","message":"AppKey 格式错误或校验未通过"}`. The
  platform's subscription pages live under `https://ai.wfdata.com`
  (successor of `open.wf.pub`), and the same body quotes the
  `x-app-key`/`X-Ca-AppKey` headers. The client sends `X-App-Key`.
- Some pages of the platform still advertise `http://` endpoints; the
  `https://` form works and is what the client uses.
- The published reference lists no documented rate limit for the keyed
  API. The client defaults to 2 requests per second; raise it only when
  your subscription says you may.

## Search (`getQuery`)

- The reference documents the body as
  `{"collections":[...],"query":<PQ expression>,"filters":[{"field","value","tags"?}],"sort":{"sorts":[{"by","order":"ASC|DESC"}],"boost_querys":...,"sort_name"?,"normalize"?},"start","rows","returned_fields"}`.
  The response is `{"documents":[...],"num_found":<int>}`.
- The live API also serves a plain record shape: one object per record
  with the values under a key named for the resource type (`Periodical`,
  `Thesis`, `Conference`, `Standard`), plain values (strings, lists,
  numbers) instead of protobuf wrapper objects, and `fields: {}` empty.
  The model accepts both shapes, keyed on `resourceType`.
- Deep paging stops at 5000 records per query (the platform's window);
  past the window the client raises `ConfigurationError` instead of
  returning empty pages.
- PQ expressions use field aliases in Chinese: `标题`/`题名` (title),
  `年份` (year), `被引频次` (cited count), `作者`, `机构`, `关键词`. Bare
  words search the default fields.
- Records repeat across pages when the underlying index moves during a
  crawl; the framework's `iterate()` offsets `start` by `rows`, which is
  what the API offers, so dedupe on `id` if your crawl must be exact.

## Documents (`getDoc`)

- The reference documents the body as
  `{"collection":<one>,"id":<id>,"returned_fields":[...]}`; the answer is
  one document object in either wire shape. The document id doubles as
  the landing-page slug: `https://d.wanfangdata.com.cn/<periodical|thesis|conference>/<id>`.
- Records for one id can live in several collections; the client passes
  `collection=` through and defaults to `OpenPeriodicalChi`.

## Not wrapped

- `/vectorsearch/query` (semantic full-text sentence search) is not
  wrapped; it returns fragments, not records. On the deferred list.
- The platform also serves patents, standards, laws, periodicals, and
  scholars through the same `getQuery`/`getDoc` routes with other
  collection codes; the client defaults to the three literature
  collections and passes other codes through `params={"collections":[...]}`.
