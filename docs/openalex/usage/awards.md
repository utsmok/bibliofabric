---
title: "OpenAlex: Awards"
---

# Awards

`client.awards` talks to the `/awards` endpoint and returns `Award` models.
Awards are grants verified against funding sources. The first block creates the
`client` that every later block on this page reuses.

```python
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```


```python
award = await client.awards.get("G6193623415")
print(award.id)
```

```text
https://openalex.org/G6193623415
```

## Count and search awards

`AwardsFilters` is the largest filter model after works. It covers `id`, `doi`, `funder_name`, `funder_award_id`, `funder_scheme`, `funding_type`, `provenance`, `collection`, `currency`, `amount`, `start_year`, `end_year`, `funded_outputs`, `funded_outputs_count`, and nested fields under `funder.*`, `lead_investigator.*`, and `institution_awarded.*`. OpenAlex documents only part of these filters; the full list is discoverable by sending an invalid filter and reading the 400 body (see [upstream quirks](../upstream-quirks.md)).

`count()` sends `per_page=1` with `select=id`, so it costs one small
request:

```python
total = await client.awards.count({"currency": "EUR"})
print(total)
```

```text
1154205
```

`search()` returns full records. This block lists the five newest awards
funded in euros:

```python
page = await client.awards.search({"currency": "EUR"}, page_size=5)
for award in page.results:
    print(award.id.rsplit("/", 1)[-1], "|", award.display_name)
```

```text
G5413323375 | Building-Integrated Structural Energy Storage: AI-Guided Design of Ductile Cementitious Composites
G3464653562 | BioPump - Biodegradable MEMS implants for heart failure recovery
G8584502180 | Unified framework for modelling progressive to catastrophic failure in fractured media
G9001311715 | Remote control of Ferroic Attributes by LIGHT
G1000436403 | UV Clues for the Cosmos: Positivity Constraints for Lorentz-Violating EFTs
```

The ids change as OpenAlex indexes new awards. Two shape notes from the live
API: `institution_awarded` is always a list, despite the singular name
(often empty), and `funded_outputs` holds raw OpenAlex work URLs as strings,
not objects. `lead_investigator.affiliation.ids` is a list of
`InvestigatorAffiliationId` objects, each with `id`, `type`, and
`asserted_by`.
