---
title: "arXiv upstream quirks"
---

# Upstream quirks

- A malformed id answers HTTP 400 with an Atom error feed. Its one entry has an `id` that starts with `https://arxiv.org/api/errors` (the `http://` spelling exists too, and the client matches both) and the reason in `summary`, for example `incorrect id format for bad-id`. A well-formed id that does not exist answers 200 with `totalResults` 0.
- An old-style id with a version (`hep-th/9711200v1`) in `id_list` answers HTTP 500, alone or with other ids. The same id without its version, and new-style ids with a version (`1706.03762v1`), answer 200.
- `id_list` results do not come back in request order: `1706.03762v1,1706.03762` answers v7 first.
- `max_results=3000` answers 3000 entries, although the documentation caps one slice at 2000. The client keeps the documented caps of 2000 per request and 30,000 per query.
- `max_results=0` answers one entry rather than a bare total, so `count()` asks for one result.
- Titles keep the line breaks and indentation of the submission; the parser collapses them to single spaces.
- Responses go through a Google Frontend and Varnish cache (`x-cache` headers) and carry no rate-limit headers. The terms of use ask for one request every three seconds over one connection.

## OAI-PMH (`oaipmh.arxiv.org`)

- The OAI-PMH endpoint lives on its own host, `https://oaipmh.arxiv.org/oai`, and answers `text/xml`. The `request` element of an answer echoes `http://oaipmh.arxiv.org/oai`, with an `http` scheme, even though the client sends `https`.
- OAI errors arrive as HTTP 200 with an `error` element in the body, per the OAI-PMH default. `verb=NoSuchVerb` answers `badVerb` and a too-early `from` bound answers `badArgument` with the reason appended, for example `start date too early`. The client therefore keeps `error_status` at `None` and reads the body on every status 200 answer.
- `Identify` reports `earliestDatestamp` 2005-09-16, granularity `YYYY-MM-DD`, and `deletedRecord` persistent. A `from` bound before that date answers `badArgument`, not an empty list.
- An empty date window answers `noRecordsMatch`, which the harvester maps to an empty page.
- `ListMetadataFormats` serves exactly `oai_dc` and `arXiv`.
- `ListIdentifiers` for one week of October 2005 answers all 326 headers on one page with no `resumptionToken` element; the client treats a missing token as the end of the list.
