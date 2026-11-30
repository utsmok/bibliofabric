---
title: INSPIRE-HEP API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.inspirehep.InspireHepClient
    options:
      members:
        - literature
        - authors
        - institutions
        - journals
        - jobs
        - seminars
        - conferences
        - experiments
        - data
        - request

The sync twin `InspireHepSyncClient` mirrors the client method for method
and exports from the same module: `from bibliofabric.inspirehep import
InspireHepSyncClient`.

## Settings

::: bibliofabric.inspirehep.InspireHepSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`get`, `search`, `iterate`, `collect`, `first`, `count`, `exists`,
`batch_get`). Only the members the client changes or adds are shown here.

::: bibliofabric.inspirehep.LiteratureResource
    options:
      members:
        - by_doi
        - by_arxiv
        - formatted
        - citations
        - iterate_citations

::: bibliofabric.inspirehep.AuthorsResource
    options:
      members:
        - by_orcid

The plain collections `InstitutionsResource`, `JournalsResource`,
`JobsResource`, `SeminarsResource`, `ConferencesResource`,
`ExperimentsResource`, and `DataResource` inherit every operation unchanged.

## Record models

The models live in `bibliofabric.inspirehep` (`LiteratureRecord`,
`AuthorRecord`, `InstitutionRecord`, `JournalRecord`, `JobRecord`,
`SeminarRecord`, `ConferenceRecord`, `ExperimentRecord`, `DataRecord`,
`CitationSummary`). Every field is optional, undeclared upstream fields
stay reachable through the pydantic `extra` data, and the models are
documented in the module docstrings.
