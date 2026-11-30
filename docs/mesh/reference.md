---
title: MeSH API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.mesh.MeshClient
    options:
      members:
        - lookup
        - records
        - sparql
        - request

The sync twin `MeshSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.mesh import MeshSyncClient`.

## Settings

::: bibliofabric.mesh.MeshSettings
    options:
      members: []

## Resources

::: bibliofabric.mesh.LookupResource
    options:
      members:
        - descriptors
        - terms
        - pairs
        - qualifiers
        - details
        - years
        - labels

::: bibliofabric.mesh.RecordsResource
    options:
      members:
        - get
        - exists

::: bibliofabric.mesh.SparqlResource
    options:
      members:
        - query
        - query_post
        - query_text
        - iterate

## Models

::: bibliofabric.mesh.MeshRecord
    options:
      members:
        - label_text

::: bibliofabric.mesh.LookupHit
    options:
      members: []

::: bibliofabric.mesh.DescriptorDetails
    options:
      members: []

::: bibliofabric.mesh.JsonLdText
    options:
      members: []

## Helpers

::: bibliofabric.mesh.normalize_mesh_id

SPARQL answers use the shared `SparqlResult` models from
`bibliofabric.sparql`; the client re-exports them.
