---
title: "HAL API reference"
---

# HAL API reference

Generated from the source with mkdocstrings. Every name below is importable
from `bibliofabric.hal`; nested value models stay importable from
`bibliofabric.hal.models`.

## Client

::: bibliofabric.hal.HalClient
    options:
      members:
        - documents
        - in_portal
        - in_collection
        - structures
        - journals
        - authors
        - domains
        - instances
        - anr_projects
        - european_projects
        - metadata
        - document_types

## Settings

::: bibliofabric.hal.HalSettings

## Resources

::: bibliofabric.hal.DocumentsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - by_doi
        - batch_get

::: bibliofabric.hal.StructuresResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - batch_get

::: bibliofabric.hal.JournalsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - batch_get

::: bibliofabric.hal.AuthorsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - batch_get

::: bibliofabric.hal.DomainsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - batch_get

::: bibliofabric.hal.InstancesResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - batch_get

::: bibliofabric.hal.ProjectsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - batch_get

::: bibliofabric.hal.MetadatasResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - batch_get

::: bibliofabric.hal.DocumentTypesResource
    options:
      members:
        - list_types

## Models

::: bibliofabric.hal.HalDocument

::: bibliofabric.hal.HalStructure

::: bibliofabric.hal.HalJournal

::: bibliofabric.hal.HalAuthor

::: bibliofabric.hal.HalDomain

::: bibliofabric.hal.HalInstance

::: bibliofabric.hal.HalProject

::: bibliofabric.hal.HalMetadata

::: bibliofabric.hal.Doctype

## Filters and helpers

::: bibliofabric.hal.DocumentFilters

::: bibliofabric.hal.document_query
