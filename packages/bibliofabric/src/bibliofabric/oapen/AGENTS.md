# OAPEN Library client

Guidelines for agents working on `bibliofabric.oapen` (the OAPEN Library,
library.oapen.org).

## What this client wraps

- REST search: `GET /rest/search` (DSpace legacy REST search) with `query`,
  `fq`, `sort`, `limit`, `offset`, and `expand=metadata,bitstreams`. The
  resource always expands metadata and bitstreams, so `OapenWork` models
  carry complete fields. `GET /rest/handle/{handle}` serves one item by
  handle. The API is documented on oapen.org ("Search using a REST API").
- OAI-PMH: `https://library.oapen.org/oai/request` through the shared
  `client.oai` harvester. Harvest with `metadata_prefix="xoai"` because
  `oai_dc` drops DOIs and `dc.type`.
- Metadata is CC0. The library also distributes the catalogs of Big Ten
  Open Books and other collection partners, so records from those projects
  arrive through this client.

## Shared DSpace code

The parsing lives in `bibliofabric/dspace/parsing.py` (imported as `bibliofabric.dspace`), which the
DOAB client shares. Field-name changes (for example a new metadata key)
usually belong there, not here. This subpackage holds only OAPEN constants,
filters, ids, and the resource. There is no `unwrapper.py` because the
shared `DspaceUnwrapper` covers the envelope.

## Upstream quirks

- The REST API is gated by source address: datacenter addresses answer
  `403 Your address is not allowed to access this API`. Verified on the
  build machine on 2026-12-12; the OAPEN documentation mentions no API key.
  The OAI-PMH endpoint answers datacenter addresses normally.
- The search response shape (a JSON array of items) comes from the
  documentation and third-party clients, not from a live check. Re-verify
  from an allowed address before relying on it; the unwrapper raises
  `APIError` on any non-array body instead of reading it as an empty
  result.
- The search answers no total, so `count()` is unsupported.
- Deleted records: DSpace answers ListRecords pages that mix live records
  with `status="deleted"` headers that carry no metadata.
  `OapenWork.from_oai` raises `ValueError` for both; filter on
  `record.header.deleted` and on `record.metadata is None` before
  converting.
- OAPEN chapter titles literally start with `Chapter `; the client keeps
  them as the repository serves them.
- DOIs live in `oapen.identifier.doi`, ISBNs in `oapen.relation.isbn`, and
  publisher and funder names in the `linkedItemsMetadata` blocks.

## Rules

- Use `uv` for everything; run `uv run python scripts/unasync.py` after
  changing `_async/` sources; never hand-edit `_sync/`.
- Tests live in `packages/bibliofabric/tests/oapen/` (`_async/` with
  pytest-httpx). Fixtures come from real responses, trimmed; the REST
  fixtures reconstruct the documented item schema with values from real
  OAI records because the REST API is gated from this network.
- Build settings in tests with every credential field explicit, for
  example `OapenSettings(_env_file=None)`.
