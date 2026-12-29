---
title: "Mendeley Data API reference"
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.mendeleydata.MendeleyDataClient
    options:
      members:
        - datasets
        - metrics
        - customers
        - oai
        - request

The sync twin `MendeleyDataSyncClient` mirrors the client method for method
and exports from the same module: `from bibliofabric.mendeleydata import
MendeleyDataSyncClient`.

## Settings

::: bibliofabric.mendeleydata.MendeleyDataSettings
    options:
      members: []

## Resources

`client.datasets`, `client.metrics`, and `client.customers` inherit `get`
and `exists` from `bibliofabric.Resource`. The public API has no list or
search route, so `search`, `iterate`, `collect`, `first`, and `count`
raise `ConfigurationError` on every resource. Only the members that the
client adds are shown here.

::: bibliofabric.mendeleydata.DatasetsResource
    options:
      members:
        - get
        - get_by_doi
        - versions
        - snapshot
        - files
        - iter_files
        - folders
        - file
        - file_url
        - download_file
        - batch_get

::: bibliofabric.mendeleydata.MetricsResource
    options:
      members:
        - get

::: bibliofabric.mendeleydata.CustomersResource
    options:
      members:
        - get

## Identifiers

::: bibliofabric.mendeleydata.normalize_mendeley_data_doi

::: bibliofabric.mendeleydata.MendeleyDataDoi
    options:
      members:
        - doi
        - versioned_doi

::: bibliofabric.mendeleydata.normalize_dataset_id

## Models

::: bibliofabric.mendeleydata.MendeleyDataDataset
    options:
      members:
        - versioned_doi
        - dataset_doi

::: bibliofabric.mendeleydata.MendeleyDataVersion

::: bibliofabric.mendeleydata.MendeleyDataFile
    options:
      members:
        - sha256
        - download_url

::: bibliofabric.mendeleydata.MendeleyDataFolder

::: bibliofabric.mendeleydata.MendeleyDataSnapshot

::: bibliofabric.mendeleydata.MendeleyDataMetrics

::: bibliofabric.mendeleydata.MendeleyDataCustomer
