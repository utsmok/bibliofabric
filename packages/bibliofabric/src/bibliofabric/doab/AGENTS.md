# DOAB client

Guidelines for agents working on `bibliofabric.doab` (the Directory of Open
Access Books, directory.doabooks.org).

## What this client wraps

- REST search: `GET /rest/search` (DSpace legacy REST search) with `query`,
  `fq`, `sort`, `limit`, `offset`, and `expand=metadata,bitstreams`. The
  resource always expands metadata and bitstreams, so `DoabWork` models
  carry complete fields. `GET /rest/handle/{handle}` serves one item by
  handle. The REST API is documented in the "DOAB REST API Advanced Search
  and Response Guide" PDF (linked from doabooks.org).
- OAI-PMH: `https://directory.doabooks.org/oai/request` through the shared
  `client.oai` harvester (`bibliofabric._async.oai.OaiPmhResource`). The
  repository offers `oai_dc`, `xoai`, and several other prefixes; harvest
  with `metadata_prefix="xoai"` because `oai_dc` drops DOIs and `dc.type`.
- Metadata is CC0.

## Shared DSpace code

The parsing lives in `bibliofabric/dspace/parsing.py` (imported as `bibliofabric.dspace`), which the
OAPEN client shares. Field-name changes (for example a new metadata key)
usually belong there, not here. This subpackage holds only DOAB constants,
filters, ids, and the resource. There is no `unwrapper.py` because the
shared `DspaceUnwrapper` covers the envelope.

## Upstream quirks

- The REST API is gated by source address: datacenter addresses answer
  `403 Your address is not allowed to access this API`. Verified on the
  build machine on 2026-12-12. The guides mention an `apikey` parameter for
  allowed callers (`DoabSettings.apikey`); it could not be verified live.
  The OAI-PMH endpoint answers datacenter addresses normally.
- The search response shape (a JSON array of items) comes from the guides
  and third-party clients, not from a live check. Re-verify from an allowed
  address before relying on it; the unwrapper raises `APIError` on any
  non-array body instead of reading it as an empty result.
- The search answers no total, so `count()` is unsupported.
- Deleted records: DSpace answers ListRecords pages that mix live records
  with `status="deleted"` headers that carry no metadata. `DoabWork.from_oai`
  raises `ValueError` for both; filter on `record.header.deleted` and on
  `record.metadata is None` before converting.
- DOIs live in `oapen.identifier.doi` (not `dc.identifier.doi`), ISBNs in
  `oapen.relation.isbn`, and publisher and funder names in the
  `linkedItemsMetadata` blocks. `dc.identifier` carries internal numeric
  ids, not DOIs.

## Rules

- Use `uv` for everything; run `uv run python scripts/unasync.py` after
  changing `_async/` sources; never hand-edit `_sync/`.
- Tests live in `packages/bibliofabric/tests/doab/` (`_async/` with
  pytest-httpx). Fixtures come from real responses, trimmed; the REST
  fixtures reconstruct the documented item schema with values from real
  OAI records because the REST API is gated from this network.
- Build settings in tests with every credential field explicit, for
  example `DoabSettings(_env_file=None, apikey=None)`.
