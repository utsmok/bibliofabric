---
title: ORCID API reference
---

## Client

::: bibliofabric.orcid.OrcidClient
    options:
      members:
        - records
        - person
        - activities

`OrcidSyncClient` exposes the same three attributes with the same
methods, without `async` and `await`; see the
[sync quick start](index.md#sync-quick-start).

## Settings

::: bibliofabric.orcid.OrcidSettings

## Resources

::: bibliofabric.orcid.RecordsResource
    options:
      members:
        - get
        - exists
        - representation
        - search
        - iterate
        - collect
        - first
        - count
        - expanded_search
        - iterate_expanded
        - csv

::: bibliofabric.orcid.PersonResource
    options:
      members:
        - personal_details
        - biography
        - researcher_urls
        - emails
        - addresses
        - keywords
        - external_identifiers
        - other_names
        - item

::: bibliofabric.orcid.ActivitiesResource
    options:
      members:
        - works
        - educations
        - employments
        - fundings
        - peer_reviews
        - distinctions
        - invited_positions
        - memberships
        - qualifications
        - research_resources
        - services
        - work
        - works_bulk
        - funding
        - peer_review
        - education
        - employment
        - affiliation_item
        - representation

## Models

::: bibliofabric.orcid.Addresses

::: bibliofabric.orcid.AffiliationItem

::: bibliofabric.orcid.ActivitiesSummary

::: bibliofabric.orcid.Biography

::: bibliofabric.orcid.Education

::: bibliofabric.orcid.Emails

::: bibliofabric.orcid.Employment

::: bibliofabric.orcid.ExpandedResult

::: bibliofabric.orcid.ExternalIdentifier

::: bibliofabric.orcid.ExternalIdentifiers

::: bibliofabric.orcid.Funding

::: bibliofabric.orcid.Keyword

::: bibliofabric.orcid.OtherName

::: bibliofabric.orcid.OtherNames

::: bibliofabric.orcid.OrcidRecord

::: bibliofabric.orcid.Person

::: bibliofabric.orcid.PersonAddress

::: bibliofabric.orcid.PersonalDetails

::: bibliofabric.orcid.ResearcherUrl

::: bibliofabric.orcid.ResearcherUrls

::: bibliofabric.orcid.SolrResult

::: bibliofabric.orcid.Work

::: bibliofabric.orcid.WorksSection
