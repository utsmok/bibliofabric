# Run comparison

Run A: nightly-20270101T030129Z

Run B: nightly-20270102T030138Z

## Targeted probes

| Probe | API | Verdict | Raw A | Raw B | Client A | Client B |
|---|---|---|---|---|---|---|
| arxiv.max-results-zero | arxiv | INCONCLUSIVE | inconclusive | inconclusive | client_guarded | client_guarded |
| clinicaltrials.csv-header-paging | clinicaltrials | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| clinicaltrials.empty-page-token | clinicaltrials | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| clinicaltrials.id-filter-ignored | clinicaltrials | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| crossref.cursor-unstable-index-date | crossref | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| crossref.doi-or-filter-zero | crossref | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| crossref.funders-location-filter | crossref | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| crossref.licenses-query-zero | crossref | INCONCLUSIVE | not_reproduced | not_reproduced | client_returned_correct | client_returned_correct |
| datacite.client-prefix-fields | datacite | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_correct |
| datacite.events-typo-date | datacite | INCONCLUSIVE | inconclusive | inconclusive | client_raised | client_raised |
| datacite.false-empty | datacite | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| datacite.ignored-filter | datacite | NEW_CONTRACT_BREAK | not_reproduced | reproduced | client_returned_correct | client_returned_silent |
| datacite.periodicals-in-repositories | datacite | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| datacite.repeat-paging | datacite | CONFIRMED_QUIRK | reproduced | reproduced | client_guarded | client_guarded |
| datacite.sparse-fieldsets | datacite | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| datacite.totals-without-client | datacite | CONFIRMED_QUIRK | reproduced | reproduced | client_guarded | client_guarded |
| dataverse.file-id-nesting | dataverse | INCONCLUSIVE | inconclusive | inconclusive | client_raised | client_raised |
| dblp.unknown-param-ignored | dblp | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| doaj.license-spelling | doaj | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| doaj.strange-query | doaj | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| doi.ra-error-in-200 | doi | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| doi.ra-prefix-only | doi | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| dryad.file-record-no-id-field | dryad | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| dryad.page-zero-aliases-one | dryad | CONFIRMED_QUIRK | reproduced | reproduced | client_guarded | client_guarded |
| dryad.reports-intermittent-empty | dryad | INTERMITTENT_FLIP | not_reproduced | reproduced | client_returned_correct | client_returned_silent |
| dryad.unknown-param-ignored | dryad | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| dspace.missing-handle-empty-404 | dspace | INCONCLUSIVE | reproduced | inconclusive | client_raised | client_raised |
| dspace.pid-find-redirect | dspace | INCONCLUSIVE | reproduced | inconclusive | client_returned_correct | client_raised |
| europepmc.article-unknown-source | europepmc | CONFIRMED_QUIRK | reproduced | reproduced | client_raised | client_raised |
| europepmc.bookxml-200-message | europepmc | INCONCLUSIVE | not_reproduced | not_reproduced | client_returned_correct | client_returned_correct |
| europepmc.cursor-repeat | europepmc | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| europepmc.grant-field-zero | europepmc | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| europepmc.grist-page-duplicates | europepmc | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| europepmc.grist-pagesize-concat | europepmc | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| figshare.unknown-param-ignored | figshare | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| gleif.agent-zero-lei | gleif | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| hal.cursor-requires-sort | hal | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| hal.default-fl | hal | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| hal.error-envelope-200 | hal | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| hal.filemain-presence-zero | hal | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| hal.filemain-rename | hal | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| hal.ref-instance-ignores-q | hal | CONFIRMED_QUIRK | reproduced | reproduced | client_raised | client_raised |
| hal.rows-ignored | hal | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| hal.unknown-fq-ignored | hal | INCONCLUSIVE | not_reproduced | not_reproduced | client_returned_correct | client_returned_correct |
| hal.versioned-uri-miss | hal | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| hkdir.dynamic-columns | hkdir | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| icite.malformed-pmid-returns-dump | icite | CONFIRMED_QUIRK | reproduced | reproduced | client_guarded | client_guarded |
| icite.unknown-pmid-200-empty | icite | CONFIRMED_QUIRK | reproduced | reproduced | client_raised | client_raised |
| identifiersdotorg.curator-review | identifiersdotorg | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| identifiersdotorg.negative-page | identifiersdotorg | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| inspirehep.invalid-q-empty | inspirehep | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| inspirehep.spires-example-zero | inspirehep | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| inspirehep.unknown-param-ignored | inspirehep | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| internetarchivescholar.fulltext-redirect | internetarchivescholar | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| issn.bad-page-size | issn | CONFIRMED_QUIRK | reproduced | reproduced | client_guarded | client_guarded |
| jct.index-missing-data-url | jct | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| jct.tj-not-found-200 | jct | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| jufo.dump-route-keys | jufo | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| jufo.ignored-param | jufo | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| jufo.issn-spelling | jufo | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| jufo.search-cap | jufo | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| jufo.type-spellings | jufo | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| lobidgnd.bogus-filter-empty | lobidgnd | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| lobidgnd.deep-offset-wrap | lobidgnd | INCONCLUSIVE | inconclusive | inconclusive | client_guarded | client_guarded |
| mendeleydata.error-in-200-body | mendeleydata | CONFIRMED_QUIRK | reproduced | reproduced | client_raised | client_raised |
| mesh.construct-triple-cap | mesh | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| mesh.empty-record-200 | mesh | CONFIRMED_QUIRK | reproduced | reproduced | client_raised | client_raised |
| mesh.intermittent-empty-200 | mesh | INCONCLUSIVE | not_reproduced | not_reproduced | client_returned_correct | client_returned_correct |
| mesh.sparql-year-graphs | mesh | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| mirabel.list-cap | mirabel | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| nihreporter.appl-ids-family | nihreporter | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| nihreporter.offset-wrap | nihreporter | INCONCLUSIVE | not_reproduced | not_reproduced | client_raised | client_raised |
| nihreporter.publications-search-ignored | nihreporter | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| nihreporter.unknown-criteria | nihreporter | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| nsfawards.capped-total | nsfawards | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| nsfawards.error-envelope | nsfawards | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| nsfawards.id-list | nsfawards | INCONCLUSIVE | not_reproduced | not_reproduced | client_returned_correct | client_returned_correct |
| nsfawards.index-drift | nsfawards | NEW_CONTRACT_BREAK | not_reproduced | reproduced | client_returned_correct | client_returned_correct |
| nsfawards.org-names-q | nsfawards | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| nsfawards.pgm-refs-empty | nsfawards | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| nsfawards.window-boundary | nsfawards | CONFIRMED_QUIRK | reproduced | reproduced | client_guarded | client_guarded |
| oaforward.csv-export-available | oaforward | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| ols.double-encoded-iri | ols | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| ols.short-form-iri-guard | ols | CONFIRMED_QUIRK | reproduced | reproduced | client_guarded | client_guarded |
| openaire.datasources-type-filter-zero | openaire | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| openaire.graph-facet-mismatch | openaire | INCONCLUSIVE | not_reproduced | not_reproduced | client_returned_correct | client_returned_correct |
| openaire.graph-funder-filter-zero | openaire | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| openaire.links-window-unpinned | openaire | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| openaire.scholix-pid-literal | openaire | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| openaire.scholix-v2-dates-ignored | openaire | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| openaire.scholix-v3-dates-zero | openaire | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| openaire.scholix-v3-linkprovider-ignored | openaire | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| openalex.parent-works-subwork | openalex | INCONCLUSIVE | not_reproduced | not_reproduced | client_returned_correct | client_returned_correct |
| openalex.spec-stale-fields | openalex | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| openapc.concept-versions-404 | openapc | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| opencitations.index-multi-id-empty | opencitations | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| opencitations.www-index-v2-wrong-service | opencitations | INCONCLUSIVE | inconclusive | inconclusive | client_na | client_na |
| openlibrary.search-ignores-unknown-param | openlibrary | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| openlibrary.subject-always-200 | openlibrary | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| opentextbooklibrary.bare-licenses-ignored | opentextbooklibrary | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| osfpreprints.citation-type-collision | osfpreprints | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| osfpreprints.invalid-date-ignored | osfpreprints | INCONCLUSIVE | not_reproduced | not_reproduced | client_raised | client_raised |
| osfpreprints.provider-name-exact | osfpreprints | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| osfpreprints.provider-route-attribute-gap | osfpreprints | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| osfpreprints.q-ignored | osfpreprints | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| osfpreprints.window-shift | osfpreprints | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| pubmed.esearch-error-200 | pubmed | CONFIRMED_QUIRK | reproduced | reproduced | client_guarded | client_guarded |
| pubmed.esearch-window-cap | pubmed | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| pubmed.esummary-unknown-uid | pubmed | CONFIRMED_QUIRK | reproduced | reproduced | client_raised | client_raised |
| pubmed.post-json-ignored | pubmed | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| pubtator.pmcids-without-pmids-400 | pubtator | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| pubtator.trailing-slash-mismatch | pubtator | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| pubtator.unknown-pmid-kills-batch | pubtator | INCONCLUSIVE | not_reproduced | not_reproduced | client_returned_correct | client_returned_correct |
| raid.malformed-identifier-empty | raid | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| raid.regeneration-repeat | raid | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| raid.shared-service-point-id | raid | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| raid.stale-embargo | raid | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| re3data.comma-array-false-empty | re3data | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| re3data.ignored-unknown-param | re3data | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| re3data.intersecting-array-values | re3data | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| re3data.legacy-ignored-params | re3data | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| re3data.partial-detail-dates | re3data | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| ror.errors-envelope | ror | CONFIRMED_QUIRK | reproduced | reproduced | client_guarded | client_guarded |
| ror.id-type-clause-value | ror | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| ror.isni-exact-case | ror | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| ror.isni-keyword-miss | ror | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| ror.page-cap | ror | CONFIRMED_QUIRK | reproduced | reproduced | client_guarded | client_guarded |
| ror.paged-repeat | ror | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| ror.parser-colon | ror | CONFIRMED_QUIRK | reproduced | reproduced | client_guarded | client_guarded |
| ror.pipe-filter | ror | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| rxiv.error-in-200 | rxiv | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| rxiv.parenthetical-doi | rxiv | CONFIRMED_QUIRK | reproduced | reproduced | client_raised | client_raised |
| rxiv.published-sentinels | rxiv | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| rxiv.version-suffixed-doi | rxiv | CONFIRMED_QUIRK | reproduced | reproduced | client_raised | client_raised |
| semanticscholar.bulk-token-repeat | semanticscholar | INCONCLUSIVE | not_reproduced | inconclusive | client_raised | client_raised |
| semanticscholar.citations-window-10000 | semanticscholar | INCONCLUSIVE | inconclusive | inconclusive | client_na | client_na |
| signposting.html-signposting | signposting | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| signposting.waf-head | signposting | INCONCLUSIVE | inconclusive | inconclusive | client_returned_correct | client_returned_correct |
| softwareheritage.snapshot-branch-pages | softwareheritage | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| thoth.missing-work-graphql-error | thoth | CONFIRMED_QUIRK | reproduced | reproduced | client_raised | client_raised |
| ukrigtr.comma-facet | ukrigtr | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| ukrigtr.past-end-pages | ukrigtr | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| ukrigtr.ukprn-lookup | ukrigtr | CONFIRMED_QUIRK | reproduced | reproduced | client_raised | client_raised |
| ukrigtr.unknown-param | ukrigtr | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |
| viaf.autosuggest-cap | viaf | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| viaf.autosuggest-prefix | viaf | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| viaf.empty-query-explain | viaf | CONFIRMED_QUIRK | reproduced | reproduced | client_guarded | client_guarded |
| viaf.malformed-cql-silent | viaf | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| viaf.quoted-vs-bare | viaf | INCONCLUSIVE | not_reproduced | not_reproduced | client_na | client_na |
| viaf.unknown-index-zero | viaf | INCONCLUSIVE | not_reproduced | not_reproduced | client_returned_correct | client_returned_correct |
| wikidata.action-error-200 | wikidata | CONFIRMED_QUIRK | reproduced | reproduced | client_raised | client_raised |
| wikidata.ignored-narrowing-params | wikidata | CONFIRMED_QUIRK | reproduced | reproduced | client_na | client_na |
| wikidata.q42-english-label | wikidata | INCONCLUSIVE | not_reproduced | not_reproduced | client_returned_correct | client_returned_correct |
| wikidata.unknown-id-two-channels | wikidata | CONFIRMED_QUIRK | reproduced | reproduced | client_raised | client_raised |
| zenodo.all-versions-collapse | zenodo | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_silent | client_returned_silent |
| zenodo.vocabularies-funders-empty | zenodo | CONFIRMED_QUIRK | reproduced | reproduced | client_returned_correct | client_returned_correct |

## Battery outcome changes

4 probe(s) moved out of an inconclusive state; recovery is not listed as a change.

| API | Probe | Kind | Outcome A | Outcome B |
|---|---|---|---|---|
| datacite | P3 | outcome_change | silent (clamp) | signalled_clamp (None) |
| datacite | P4 | outcome_change | honored (None) | silent (repeat) |
| wikidata | P4 | outcome_change | body_signalled (None) | honored (None) |

## Client outcome changes

| API | Probe | Client A | Client B | Worse |
|---|---|---|---|---|
| datacite | P2 | client_returned_silent | client_returned_correct | None |
| openlibrary | P4 | client_returned_correct | client_raised | None |
