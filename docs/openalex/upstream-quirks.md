# Upstream quirks

Findings from verifying the live OpenAlex API against its OpenAPI spec and documentation in June 2026. Where a mismatch affects OpenAlex, the workaround is noted. All reproduction URLs worked without an API key at the time.

## The OpenAPI spec is stale; the live API is ground truth

Across all nine entity endpoints, the live API returns 50+ fields that the [spec](https://developers.openalex.org/api-reference/openapi.json) does not model, and models 3 fields that the live API does not return (`longest_name` and `parsed_longest_name` on authors, `content_url` on works).

Highlights per entity:

| Entity | Live fields missing from spec | Spec fields absent from live API |
|---|---|---|
| Works | `apc_list`, `apc_paid`, `concepts`, `content_urls`, `corresponding_author_ids`, `corresponding_institution_ids`, `countries_distinct_count`, `has_fulltext`, `institutions`, `institutions_distinct_count`, `is_xpac`, `locations_count` | `content_url` |
| Authors | `block_key`, `full_name`, `raw_author_names`, `topic_share`, `x_concepts` | `longest_name`, `parsed_longest_name` |
| Sources | `alternate_titles`, `apc_prices`, `country_code`, `first_publication_year`, `is_core`, `is_high_oa_rate`, `is_high_oa_rate_since_year`, `is_in_doaj_since_year`, `is_in_scielo`, `is_ojs`, `last_publication_year`, `oa_flip_year`, `oa_works_count`, `societies`, `topic_share`, `topics` | none |
| Institutions | `associated_institutions`, `international`, `is_super_system`, `repositories`, `roles`, `status`, `topic_share`, `topics`, `type_id` | none |
| Topics | `siblings` | none |
| Publishers | `homepage_url`, `image_thumbnail_url`, `image_url`, `roles`, `summary_stats` | none |
| Funders | `awards_count`, `roles`, `summary_stats` | `grants_count`, `works_api_url` |
| Awards | `institution_awarded`, `primary_topic`, `topics` | none |

Two spec errors are more than omissions:

- `content_url` in the spec is a nullable string; the live API returns `content_urls`, an object with `pdf` and `grobid_xml` keys. The spec has the wrong name and the wrong type. OpenAlex models `Work.content_urls` as an object.
- The funder spec still says `grants_count`; the live API returns `awards_count`. OpenAlex models `Funder.awards_count`.

OpenAlex's models use `extra="allow"` everywhere, so fields that are missing from the spec and from the models still survive parsing.

## The /links endpoint only answers queries that name a work

On 2026-11-29, `/links` without `filter=origin:` or `filter=target:` returned
HTTP 400 ("Name a work ..."). `group_by` and `sample` are rejected even when
combined with the filter, and `/links/{id}` returns 404 ("OpenAlex ID format
not recognized") because link records carry no `id` field at all. The client
guards `search`/`count`/`iterate`/`first`/`collect` (they require an
`origin` or `target` filter) and raises `ConfigurationError` for
`get`/`exists`/`batch_get`/`group_by`/`iterate_group_by`/`sample` before any
request; `origin()` and `target()` are the intended reads.

## Documentation gaps

- `per_page` was documented as capped at 100 while 200 still worked. The August 2026 documentation update now documents 100 as the supported maximum; 200 is deprecated legacy behavior slated for removal. OpenAlex caps at 100.
- The `llms.txt` endpoint list omits `/awards`, although the endpoint serves ~14.7M records with full spec coverage.
- `institution_awarded` on awards is returned on every record but appears in neither the spec nor the docs pages.
- The awards filter table lists about 23 filters while the API accepts 38+. The undocumented ones include `institution_awarded.continent`, `.country_code`, `.id`, `.lineage`, `.ror`, `.type`; `lead_investigator.affiliation.country`, `.affiliation.name`, `.family_name`, `.given_name`, `.orcid`; and `primary_topic.domain.id`, `.field.id`, `.id`, `.subfield.id` (and the same `topics.*` set). Send an invalid filter and read the 400 body to get the full list; `AwardsFilters` covers them.

## Live behaviors worth knowing

- `institution_awarded` is always a list, sometimes empty, despite the singular name. Each element has `id`, `display_name`, `ror`, `country_code`, `type`, `lineage`.
- `funded_outputs` on awards returns raw OpenAlex work URLs as strings, while sibling relationships such as `funder` return structured objects.
- Source `ids` no longer include a `fatcat` key. The removal was undocumented.
- Filter names and entity field names often differ (`best_oa_location` field vs `best_open_version` filter; `open_access.is_oa` field vs top-level `is_oa` filter). The filter models encode the filter names, not the field names.
- The polite pool is gone. Since February 2026 OpenAlex ignores `mailto` and meters unkeyed traffic at $0.10/day per IP. See [errors, retries, and rate limits](errors.md).
- The API has no version in its base URL and no changelog; breaking changes (field renames, removals) happen silently. Trust the live API over any static schema.
