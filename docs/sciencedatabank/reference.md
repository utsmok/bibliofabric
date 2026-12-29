---
title: Science Data Bank API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.sciencedatabank.ScienceDataBankClient
    options:
      members:
        - datasets
        - download_base_url
        - request

The sync twin `ScienceDataBankSyncClient` mirrors the client method for
method and exports from the same module: `from
bibliofabric.sciencedatabank import ScienceDataBankSyncClient`.

## Settings

::: bibliofabric.sciencedatabank.ScienceDataBankSettings
    options:
      members: []

## Resource

`DatasetsResource` is not a `Resource` subclass: the repository has no
route per record. It is a small class with three methods.

::: bibliofabric.sciencedatabank.DatasetsResource
    options:
      members:
        - resolve
        - files
        - download

## Models

The models live in `bibliofabric.sciencedatabank.models` and are re-exported
from the top-level package. They are plain Pydantic models with
`extra="allow"`.

::: bibliofabric.sciencedatabank.models.DatasetHeader
    options:
      members:
        - title
        - dataset_id
        - listing_version

::: bibliofabric.sciencedatabank.models.DatasetTitle
    options:
      members: []

::: bibliofabric.sciencedatabank.models.FileEntry
    options:
      members:
        - name
        - is_file
        - checksum

::: bibliofabric.sciencedatabank.models.ListingEnvelope
    options:
      members: []

## Helpers

The module constants `DEFAULT_BASE_URL`, `LISTING_PATH`,
`DEFAULT_DOWNLOAD_BASE_URL`, `DATACITE_DOI_URL`, `SUCCESS_CODE`,
`PAGE_SIZE`, and `DOI_PREFIXES` live in `bibliofabric.sciencedatabank.dialect`
and are exported from the top-level package.

::: bibliofabric.sciencedatabank.is_sciencedatabank_doi
    options:
      members: []

::: bibliofabric.sciencedatabank.parse_dataset_reference
    options:
      members: []

::: bibliofabric.sciencedatabank.listing_version
    options:
      members: []
