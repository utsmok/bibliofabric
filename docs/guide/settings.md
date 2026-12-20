---
title: "Settings and credentials"
---

# Settings and credentials

Every client reads its settings from a pydantic-settings class. The class
loads environment variables with the client's own prefix and a `.env` file in
the working directory, so the same code runs with and without credentials.
[The overview](index.md) shows a full constructor example with Crossref.

## How a client finds its settings

Calling `OpenAlexClient()` with no arguments builds an `OpenAlexSettings`
object from those sources: it reads `OPENALEX_`-prefixed environment
variables and a `.env` file in the working directory. Real environment
variables win over `.env`, and constructor arguments win over both:

```python
from bibliofabric.openalex import OpenAlexClient, OpenAlexSettings

# The environment exports OPENALEX_TIMEOUT=12.5.
settings = OpenAlexSettings()
print(settings.timeout)

client = OpenAlexClient(OpenAlexSettings(timeout=5.0))
print(client.settings.timeout)
```

```text
12.5
5.0
```

The settings live on the client as `client.settings`. Most client
constructors also take `mailto=`, and a client with credentials takes each
credential field as a keyword, such as `api_key=` on `OpenAlexClient` or
`access_token=` on `OrcidClient`. The exceptions are Software Heritage,
CORE, PubMed, and PubTator, whose constructors take no `mailto=`. A keyword
overrides the settings object and the environment. There are no constructor
keywords for the other tunables; pass a settings object for those.

## Fields every client shares

Every settings class inherits these fields from `BaseApiSettings`.
The examples name the OpenAlex variables; each client uses its own prefix.

| Field | Controls | Default | For example |
|---|---|---|---|
| `timeout` | Request timeout in seconds | `30.0` | `OPENALEX_TIMEOUT` |
| `max_retries` | Retries per request | `3` | `OPENALEX_MAX_RETRIES` |
| `max_retry_wait` | Upper bound on one retry wait, in seconds | `60.0` | `OPENALEX_MAX_RETRY_WAIT` |
| `max_requests_per_second` | Client-side rate limit | per API | `OPENALEX_MAX_REQUESTS_PER_SECOND` |
| `max_concurrency` | Concurrent requests in flight | per API | `OPENALEX_MAX_CONCURRENCY` |
| `user_agent` | The `User-Agent` header sent with every request | built from the package name and version | `OPENALEX_USER_AGENT` |
| `mailto` | Contact address appended to the `User-Agent` | unset | `OPENALEX_MAILTO` |
| `cache_enabled` | Serve `GET` responses from an HTTP cache | off | `OPENALEX_CACHE_ENABLED` |
| `cache_ttl` | Seconds a cached `GET` response stays fresh | per API | `OPENALEX_CACHE_TTL` |
| `cache_sqlite_path` | SQLite file for the cache; unset keeps it in memory | unset | `OPENALEX_CACHE_SQLITE_PATH` |

The defaults for `max_requests_per_second` and `max_concurrency` follow each
API's documented limits, so a client may override the core default; the
client's settings reference states the value. The remaining base-class
fields cover special cases (`connect_timeout`, `follow_redirects`,
`rate_limits`, the window caps `max_requests_per_window`, `window_seconds`,
and `window_limits`, and the quota knobs `quota_exceeded` and
`max_quota_wait`); they are documented in the core settings reference.

Retries, rate limits, and the exceptions that these fields govern are covered in
[Errors and retries](errors.md).

## Every client

The table comes from importing every subpackage and reading each settings
class's `model_fields` and `model_config`. Every credential is optional, and
every client constructs without one. Without its credential, an API may
answer slower, with lower rate limits, or with errors on the routes that
need the key.

| Subpackage | Async client | Sync client | Settings class | Prefix | Credentials |
|---|---|---|---|---|---|
| `bibliofabric.openalex` | `OpenAlexClient` | `OpenAlexSyncClient` | `OpenAlexSettings` | `OPENALEX_` | Optional `OPENALEX_API_KEY` |
| `bibliofabric.openaire` | `OpenAireClient` | `OpenAireSyncClient` | `OpenAireSettings` | `OPENAIRE_` | Optional `OPENAIRE_CLIENT_ID`, `OPENAIRE_CLIENT_SECRET`, `OPENAIRE_REFRESH_TOKEN` |
| `bibliofabric.crossref` | `CrossrefClient` | `CrossrefSyncClient` | `CrossrefSettings` | `CROSSREF_` | Optional `CROSSREF_PLUS_TOKEN` |
| `bibliofabric.ror` | `RorClient` | `RorSyncClient` | `RorSettings` | `ROR_` | Optional `ROR_CLIENT_ID` (redacted `Client-Id` header) |
| `bibliofabric.zenodo` | `ZenodoClient` | `ZenodoSyncClient` | `ZenodoSettings` | `ZENODO_` | Optional `ZENODO_API_TOKEN`, or OAuth2 `ZENODO_OAUTH_CLIENT_ID` and `ZENODO_OAUTH_CLIENT_SECRET` |
| `bibliofabric.datacite` | `DataCiteClient` | `DataCiteSyncClient` | `DataCiteSettings` | `DATACITE_` | None |
| `bibliofabric.opencitations` | `OpenCitationsClient` | `OpenCitationsSyncClient` | `OpenCitationsSettings` | `OPENCITATIONS_` | Optional `OPENCITATIONS_ACCESS_TOKEN` (redacted `authorization` header) |
| `bibliofabric.doi` | `DoiClient` | `DoiSyncClient` | `DoiSettings` | `DOI_` | None |
| `bibliofabric.semanticscholar` | `SemanticScholarClient` | `SemanticScholarSyncClient` | `SemanticScholarSettings` | `SEMANTICSCHOLAR_` | Optional `SEMANTICSCHOLAR_API_KEY` |
| `bibliofabric.orcid` | `OrcidClient` | `OrcidSyncClient` | `OrcidSettings` | `ORCID_` | Optional `ORCID_ACCESS_TOKEN`, `ORCID_CLIENT_ID`, `ORCID_CLIENT_SECRET` |
| `bibliofabric.europepmc` | `EuropePmcClient` | `EuropePmcSyncClient` | `EuropePmcSettings` | `EUROPEPMC_` | None |
| `bibliofabric.wikidata` | `WikidataClient` | `WikidataSyncClient` | `WikidataSettings` | `WIKIDATA_` | None |
| `bibliofabric.doaj` | `DoajClient` | `DoajSyncClient` | `DoajSettings` | `DOAJ_` | None |
| `bibliofabric.issn` | `IssnClient` | `IssnSyncClient` | `IssnSettings` | `ISSN_` | None |
| `bibliofabric.arxiv` | `ArxivClient` | `ArxivSyncClient` | `ArxivSettings` | `ARXIV_` | None |
| `bibliofabric.rxiv` | `RxivClient` | `RxivSyncClient` | `RxivSettings` | `RXIV_` | None |
| `bibliofabric.clinicaltrials` | `ClinicalTrialsClient` | `ClinicalTrialsSyncClient` | `ClinicalTrialsSettings` | `CLINICALTRIALS_` | None |
| `bibliofabric.inspirehep` | `InspireHepClient` | `InspireHepSyncClient` | `InspireHepSettings` | `INSPIREHEP_` | None |
| `bibliofabric.hal` | `HalClient` | `HalSyncClient` | `HalSettings` | `HAL_` | None |
| `bibliofabric.dblp` | `DblpClient` | `DblpSyncClient` | `DblpSettings` | `DBLP_` | Optional `DBLP_APP` (application identifier, not a secret) |
| `bibliofabric.gleif` | `GleifClient` | `GleifSyncClient` | `GleifSettings` | `GLEIF_` | None |
| `bibliofabric.dryad` | `DryadClient` | `DryadSyncClient` | `DryadSettings` | `DRYAD_` | Optional `DRYAD_CLIENT_ID`, `DRYAD_CLIENT_SECRET` |
| `bibliofabric.figshare` | `FigshareClient` | `FigshareSyncClient` | `FigshareSettings` | `FIGSHARE_` | Optional `FIGSHARE_API_TOKEN` |
| `bibliofabric.nihreporter` | `NihReporterClient` | `NihReporterSyncClient` | `NihReporterSettings` | `NIHREPORTER_` | None |
| `bibliofabric.dataverse` | `DataverseClient` | `DataverseSyncClient` | `DataverseSettings` | `DATAVERSE_` | Optional `DATAVERSE_API_KEY` |
| `bibliofabric.softwareheritage` | `SoftwareHeritageClient` | `SoftwareHeritageSyncClient` | `SoftwareHeritageSettings` | `SOFTWAREHERITAGE_` | None |
| `bibliofabric.openpolicyfinder` | `OpenPolicyFinderClient` | `OpenPolicyFinderSyncClient` | `OpenPolicyFinderSettings` | `OPENPOLICYFINDER_` | Optional `OPENPOLICYFINDER_API_KEY` |
| `bibliofabric.osfpreprints` | `OsfPreprintsClient` | `OsfPreprintsSyncClient` | `OsfPreprintsSettings` | `OSFPREPRINTS_` | Optional `OSFPREPRINTS_API_KEY` |
| `bibliofabric.ukrigtr` | `UkriGtrClient` | `UkriGtrSyncClient` | `UkriGtrSettings` | `UKRIGTR_` | None |
| `bibliofabric.core` | `CoreClient` | `CoreSyncClient` | `CoreSettings` | `CORE_` | Optional `CORE_API_KEY` |
| `bibliofabric.raid` | `RaidClient` | `RaidSyncClient` | `RaidSettings` | `RAID_` | None |
| `bibliofabric.nsfawards` | `NsfAwardsClient` | `NsfAwardsSyncClient` | `NsfAwardsSettings` | `NSFAWARDS_` | None |
| `bibliofabric.mirabel` | `MirabelClient` | `MirabelSyncClient` | `MirabelSettings` | `MIRABEL_` | Optional `MIRABEL_PARTNER_KEY` |
| `bibliofabric.mesh` | `MeshClient` | `MeshSyncClient` | `MeshSettings` | `MESH_` | None |
| `bibliofabric.lobidgnd` | `LobidGndClient` | `LobidGndSyncClient` | `LobidGndSettings` | `LOBIDGND_` | None |
| `bibliofabric.identifiersdotorg` | `IdentifiersDotOrgClient` | `IdentifiersDotOrgSyncClient` | `IdentifiersDotOrgSettings` | `IDENTIFIERSDOTORG_` | None |
| `bibliofabric.hkdir` | `HkdirClient` | `HkdirSyncClient` | `HkdirSettings` | `HKDIR_` | None |
| `bibliofabric.signposting` | `SignpostingClient` | `SignpostingSyncClient` | `SignpostingSettings` | `SIGNPOSTING_` | None |
| `bibliofabric.jufo` | `JufoClient` | `JufoSyncClient` | `JufoSettings` | `JUFO_` | None |
| `bibliofabric.pubmed` | `PubmedClient` | `PubmedSyncClient` | `PubmedSettings` | `PUBMED_` | Optional `PUBMED_API_KEY` |
| `bibliofabric.re3data` | `Re3dataClient` | `Re3dataSyncClient` | `Re3dataSettings` | `RE3DATA_` | None |
| `bibliofabric.viaf` | `ViafClient` | `ViafSyncClient` | `ViafSettings` | `VIAF_` | None |
| `bibliofabric.nasads` | `NasAdsClient` | `NasAdsSyncClient` | `NasAdsSettings` | `NASADS_` | Optional `NASADS_API_TOKEN` |
| `bibliofabric.base` | `BaseClient` | `BaseSyncClient` | `BaseSettings` | `BASE_` | Optional `BASE_API_KEY` |
| `bibliofabric.openlibrary` | `OpenLibraryClient` | `OpenLibrarySyncClient` | `OpenLibrarySettings` | `OPENLIBRARY_` | None |
| `bibliofabric.openapc` | `OpenapcClient` | `OpenapcSyncClient` | `OpenapcSettings` | `OPENAPC_` | Optional `OPENAPC_API_TOKEN` |
| `bibliofabric.jct` | `JctClient` | `JctSyncClient` | `JctSettings` | `JCT_` | None |
| `bibliofabric.opentextbooklibrary` | `OpenTextbookLibraryClient` | `OpenTextbookLibrarySyncClient` | `OpenTextbookLibrarySettings` | `OPENTEXTBOOKLIBRARY_` | None |
| `bibliofabric.icite` | `ICiteClient` | `ICiteSyncClient` | `ICiteSettings` | `ICITE_` | None |
| `bibliofabric.doab` | `DoabClient` | `DoabSyncClient` | `DoabSettings` | `DOAB_` | Optional `DOAB_APIKEY` |
| `bibliofabric.oapen` | `OapenClient` | `OapenSyncClient` | `OapenSettings` | `OAPEN_` | None |
| `bibliofabric.openstax` | `OpenStaxClient` | `OpenStaxSyncClient` | `OpenStaxSettings` | `OPENSTAX_` | None |
| `bibliofabric.pubtator` | `PubtatorClient` | `PubtatorSyncClient` | `PubtatorSettings` | `PUBTATOR_` | None |
| `bibliofabric.nssd` | `NssdClient` | `NssdSyncClient` | `NssdSettings` | `NSSD_` | None |
| `bibliofabric.yiigle` | `YiigleClient` | `YiigleSyncClient` | `YiigleSettings` | `YIIGLE_` | None |
| `bibliofabric.wanfang` | `WanfangClient` | `WanfangSyncClient` | `WanfangSettings` | `WANFANG_` | Required `WANFANG_API_KEY` |

Optional credentials raise no error when left unset; what a key changes for
one API, such as Semantic Scholar's, is described on that client's page.

Three optional identifiers are not secrets: `ROR_CLIENT_ID` is sent as a
`Client-Id` header to ror.org, `OPENCITATIONS_ACCESS_TOKEN` as a redacted
`authorization` header that OpenCitations uses to count unique users, and
`DBLP_APP` names your application in the `app=` query parameter of
api.dblp.org. They identify your traffic to the API operator; none of them
changes the data you can read.
