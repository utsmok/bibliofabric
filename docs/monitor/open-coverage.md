# Open coverage

The monitor does not probe everything the client depends on. This page
lists what is missing, cheapest first, so the next sessions can pick
work from a single place. Nothing here blocks a release.

## Cheap probes to add

One targeted probe each, no new credentials:

- datacite: a junk DOI and an unresolvable prefix.
- opencitations: an empty citation list for a well-formed DOI.
- europepmc: an invalid external-id query shape.
- openlibrary: an edition key with a trailing slash.
- wikidata: a malformed entity id (P2 covers the size clamp).
- dblp: a query with only stop words (zero hits).

## Classifier gaps

Known places where the bare classifier returns something weaker than
the contract deserves:

- lobidgnd P5 expects status 500 as the documented answer; the outcome
  vocabulary has no documented-500 state, so it reads as BODY_SIGNALED.
- hkdir P6 answers 204 with no body; the count extractor cannot read
  anything, so the row lands on the inconclusive side.
- viaf P3 has documented_max 250 against a requested 10, so the clamp
  path cannot fire; the row always reads honored.
- dblp gates bare requests behind a challenge page when the cookie is
  missing; the battery reads transport errors, not the gate.
- arxiv answers 500 on some burst patterns; every 5xx retry classifies
  the row inconclusive, so the true rate is invisible.
- crossref answers a deep-offset request with a cursor echo; the
  next-link check can misread the echo as a clamp signal
  (classify.py, the p4 next-link branch).
- OAI_PMH resumption tokens and SRU startRecord use response-side
  paging; the offset extractor covers only request-side offsets, so
  those P4 rows read honored without checking.

## Alerts wanted

The nightly gate fails only on the rules listed in the gate header.
Worth adding as data lands:

- a new contract break that repeats across two runs (NEW_CONTRACT_BREAK
  is printed, not fatal, today).
- a battery change repeated in the same direction twice.
- an api_crash row or an API missing from a run (an API-wide crash
  produces one api_crash row today; the gate does not see it).
- an inconclusive jump: a probe inconclusive in the new run when it was
  definite in the baseline.

## Known recording gaps

- The client leg records outcomes but not the requests the client sent,
  so a silent client answer cannot be replayed from the run data.
- Schema and help endpoints are not diffed; a new required field or a
  renamed filter on an upstream API surfaces only as a client error.
