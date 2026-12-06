---
title: 'bibliofabric: typed clients for 45 open scholarly metadata APIs'
tags:
  - Python
  - scholarly metadata
  - bibliometrics
  - open science
  - research information
authors:
  - name: Samuel Mok
    orcid: 0000-0000-0000-0000
    affiliation: 1
affiliations:
  - name: University of Twente, The Netherlands
    index: 1
date: 6 December 2026
bibliography: paper.bib
---

# Summary

Research libraries, universities, and scientometric researchers build software on top of open scholarly metadata. Publication records live in OpenAlex and Crossref, researcher profiles in ORCID, organizations in ROR, datasets in Zenodo and DataCite, and clinical study records in ClinicalTrials.gov. Each service exposes a web API with its own parameter names, paging rules, and error formats, so every new project starts by writing another HTTP client. bibliofabric is a Python library that puts one typed client in front of 45 of these APIs. Every client exposes the same methods, `get()`, `search()`, `iterate()`, `collect()`, `first()`, `count()`, and `batch_get()`, decodes records into typed models, and raises typed errors, so an application that talks to many APIs writes one style of code. Each client comes in an async form and in a generated sync form. The library also normalizes identifiers such as DOIs and ORCIDs, and its models keep fields that a provider adds, so schema changes do not destroy data.

# Statement of need

Software that studies or manages scholarly output rarely talks to one API. A bibliometrics pipeline joins publication records from OpenAlex with citation links from OpenCitations, funder records from Crossref, and researcher profiles from ORCID. A university research-information system adds Zenodo, DataCite, and ROR. The APIs differ in small but costly ways. OpenAlex pages by cursor, Crossref by deep cursor or by offset inside a 10,000-result window, and BASE by offset capped at 999 results. Parameter names, response envelopes, and identifier formats differ too. Writing one HTTP client per API means reimplementing paging, retries, rate limits, key handling, and identifier cleanup for every source, and each copy drifts from the others.

The failure modes are quiet. Some APIs answer HTTP 200 with an error payload in the body, or return fewer records than the announced total. A pipeline that does not check for this stores partial data and reports success. bibliofabric turns these cases into explicit results. Each API declares its paging dialect and envelope shape, the shared engine stops at declared windows instead of walking past them, unwrappers raise typed errors when a successful response hides a failure, and typed exceptions separate rate limits from missing records.

The audience is developers of library systems, research-information platforms, and bibliometric tooling. bibliofabric already supports one platform in production: Open Journal Browser at the University of Twente, whose harvesting and enrichment code imports bibliofabric in 54 modules covering 14 of its API families.

# State of the field

Most client libraries serve one source. pyalex for Python and openalexR for R wrap OpenAlex [@pyalex; @openalexR]. habanero and crossrefapi wrap Crossref [@habanero; @crossrefapi], and the datacite package wraps the DataCite metadata store and REST APIs [@datacite]. These clients are mature, but a project that needs several sources installs several libraries with different method names, paging models, exception types, and test coverage.

A second group of tools combines several sources for analysis or storage. Alexandria3k extracts bibliographic datasets into SQLite for scientometric analysis [@alexandria3k]. Ricgraph links records from research systems in a property graph [@ricgraph]. pyBiblioNet runs network-based bibliometric analysis [@pybiblionet]. These tools answer analysis questions; they are not client libraries that an application can embed for live access to many APIs.

bibliofabric sits between the groups as one embeddable library that covers 45 live APIs on a shared typed core. It was built rather than contributed to a single-source client because the value it adds (one method set, one error model, one dialect declaration per API, and one generated sync twin per async client) is a property of the shared core, and no existing project provides that core. For the index itself, OpenAlex is described by Priem et al. [@openalex].

# Software design

bibliofabric is async first. The async modules are the source of truth, and the `unasync` tool generates the sync twins from them through `scripts/unasync.py`, so the two flavors cannot drift [@unasync]. The test suite holds 6,125 tests. Of these, 3,553 are written against the async core and 2,572 are generated twins that exercise the sync flavor on the same scenarios. The package needs Python 3.12 or later and depends on httpx, pydantic, pydantic-settings, and tenacity.

Each API declares its query dialect as a `QueryDialect` record, and the package holds 57 of them. A dialect names the query, page, page size, cursor, and select parameters, states the page size ceiling, and declares any offset window. The shared `iterate()` and `collect()` loops read these declarations, so a walk stops at a declared window instead of repeating a page or losing records past a cap. Responses that page through HTTP Link headers have a dedicated parser.

Each API also implements a `ResponseUnwrapper` that reads records, totals, and cursors out of its envelope. Hidden failures surface here. BASE returns Solr error XML inside a normal 200 response, and some envelopes carry non-numeric totals. The unwrappers raise `APIError` with the request and response attached instead of returning an empty page. Records that fail validation raise `ValidationError` by default, or a harvest can pass `on_error="skip"` and collect the failures in a list.

Rate limiting works per client and per rate class. Settings cap requests per window through `window_limits`, clients declare the quota headers they watch for limit, remaining, and reset values, and a remaining count of zero latches an exhausted-quota hold that raises `QuotaExhaustedError` instead of spending another request. Retryable responses, including rate limits, retry with backoff through tenacity.

Records decode into pydantic models configured to keep unknown fields, so a provider schema change adds data instead of dropping the record. Identifiers arrive in several forms, and `ids.py` normalizes 17 of them, from DOI and ORCID to ARK, SWHID, and SPDX, with validation predicates alongside. A Signposting client reads the typed links of a landing page or DOI, including RFC 9264 link sets [@rfc9264]. All errors derive from one `BibliofabricError` base that covers configuration, authentication, network and timeout faults, API errors with not-found and rate-limit subclasses, quota exhaustion, and record validation.

# Research impact statement

bibliofabric carries the MIT license and is documented at https://utsmok.github.io/bibliofabric/ with a usage guide and per-API pages. Development has been public since February 2025, and the repository holds 558 commits and 33 tagged releases at version 0.12.1 as of December 2026. Its main research use so far is Open Journal Browser at the University of Twente, a production service whose harvest and enrichment jobs reach 14 API families through bibliofabric. A companion package on a development branch, bibliofabric-monitor, sends the same conformance probes to every live API, once with bare HTTP and once through bibliofabric, and stores the classified outcomes so that later runs show upstream changes. No peer-reviewed publication has yet described an application of the library. Every count in this paper can be reproduced from the repository with text search and pytest collection.

# AI usage disclosure

Generative AI tools assisted with parts of the implementation, the documentation, and this manuscript. The author reviewed every change, the test suite covers both client flavors, and each factual claim in this paper was checked against the repository. The author takes full responsibility for the software and the paper.

# Acknowledgements

The author acknowledges no external financial support for this work.

# References
