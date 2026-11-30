# bibliofabric.codemeta: Project Guide

`bibliofabric.codemeta` is a pure-parser package, not an API client: it
parses `codemeta.json` (CodeMeta JSON-LD) and `CITATION.cff` (Citation File
Format YAML) into typed Pydantic models. There is no client class, no
settings class, and no sync twin, because there is no HTTP base URL; the
core `BaseApiClient` requires a base URL and builds an `httpx.AsyncClient`
eagerly, and `ror/dump.py` already established the pattern of shipping
local-file loaders as plain sync functions.

## Architecture

| File(s) | Role |
|---|---|
| `parse.py` | `parse_codemeta(source)` and `parse_cff(source)` take a mapping, JSON/YAML text, or bytes; `parse_codemeta_file(path)` and `parse_cff_file(path)` read a path. Everything raises `bibliofabric.ValidationError` on failure. |
| `models/codemeta.py` | `CodemetaRecord` (`extra="forbid"`), `CodemetaAgent`, `CodemetaCreativeWork` (`extra="allow"`). The record field list is the union of the published CodeMeta 2.0, 3.0, and 4.0 context terms; `contIntegration`/`continuousIntegration` share one field through `AliasChoices`. JSON-LD `@context`, `@id`/`id`, `@type`/`type` map to `context`, `id`, `entity_type`; an `@context` array keeps its CodeMeta entry. `programmingLanguage`, `softwareRequirements`, and `softwareSuggestions` accept `ComputerLanguage`/`SoftwareApplication` objects as well as strings, because codemetar writes objects; `softwareRequirements` also flattens the keyed `{"1": {...}}` form and drops `null` entries. |
| `models/cff.py` | `CffRecord`, `CffReference`, `CffPerson`, `CffEntity`, `CffIdentifier` (all `extra="forbid"`, kebab-case wire names through `AliasGenerator`). `CffActor` is the person/entity union. `WireStr` turns YAML number literals such as `version: 1.0` back into strings. |
| `_sync/` | Does not exist: nothing in the package is async. |

## Validation rules

- codemeta: `@context` must be a string naming CodeMeta, or an array with
  one string entry that names CodeMeta (structured contexts and `@graph`
  raise), `@type` must be in `RECORD_TYPES`, and
  every key must be a term of the vocabulary union. Agents must have
  `@type` in `AGENT_TYPES` when they carry one.
- cff: `cff-version`, `title`, `message`, `authors` are required;
  `cff-version` must match `1.2.3` shape but need not be 1.2.0 (real files
  declare 1.0.x); unknown keys raise because the 1.2.0 schema sets
  `additionalProperties: false`; `orcid` must match the 1.2.0
  `https://orcid.org/` pattern; reference `month` is 1 to 12.
- Legacy tolerance: entity fields accept the plain strings CFF 1.0 files
  write; codemeta agent fields wrap single objects into lists.

## Testing

Tests live in `packages/bibliofabric/tests/codemeta/` directly (no
`_async/`, so the root conftest generates no twins) and run once. The six
fixtures are real files from public repositories, with source repository
and license listed in each test module docstring; never synthesize or edit
them. Run with `uv run pytest packages/bibliofabric/tests/codemeta`.

## Upstream quirks

See `docs/codemeta/upstream-quirks.md` for the full list; the short
version: context URLs vary, JSON-LD keywords appear with and without `@`,
terms were renamed across CodeMeta versions, files declare CFF versions
that never existed, and schema-invalid files (top-level `journal`,
`http://` ORCIDs) exist in the wild and are rejected.

## Dependencies

`pyyaml` was added to `packages/bibliofabric/pyproject.toml` for
`yaml.safe_load`; it is the only dependency this package adds.

## Deliberate deviations from the repo conventions

- Text fields are `str | None`, not `SafeStr`: a parser must keep "absent"
  (`None`) distinct from "empty" (`""`), and `SafeStr` coerces `None` to
  `""`.
- `CodemetaRecord` uses `extra="forbid"`, not `extra="allow"`: rejecting
  unknown keys is the vocabulary check the package exists for.
