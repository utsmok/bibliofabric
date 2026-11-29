---
title: "DataCite: Events"
---

# Events

The `events` resource reads the [event log](https://support.datacite.org/reference/get_events.md)
that DataCite feeds from DOI landing pages, Content Negotiation, and
Crossref: citations, references, resolutions, and views between
identifiers. Events are write-once records with no update or delete. The
snippets of this page run top to bottom with top-level `await`, and the
first block creates the `client` every later block reuses.

## Search events

Always pass at least one filter. The unfiltered `/events` route walks the
full history and stalls for tens of seconds, while a filtered query
answers in seconds. `EventFilters` covers `doi`, `subj_id`, `obj_id`,
`relation_type_id`, `source_id`, `orcid`, `citation_type`, and
`year_month`, among others.

```python
from bibliofabric.datacite import DataCiteClient, EventFilters

client = DataCiteClient()

page = await client.events.search(EventFilters(doi="10.5438/0012"), page_size=5)
print(page.total, "events for 10.5438/0012")
for event in page.results[:3]:
    print("   subj:", event.subj_id)
    print(
        "   relation:",
        event.relation_type_id,
        "| source:",
        event.source_id,
        "| total:",
        event.total,
    )
    print("   occurred:", event.occurred_at)
```

```text
26 events for 10.5438/0012
   subj: https://api.datacite.org/reports/80169585-58cc-406e-a4be-b8ee84dd63c1
   relation: total-resolutions-machine | source: datacite-resolution | total: 8
   occurred: 2019-06-01T00:00:00.000Z
   subj: https://api.datacite.org/reports/80169585-58cc-406e-a4be-b8ee84dd63c1
   relation: unique-resolutions-regular | source: datacite-resolution | total: 9
   occurred: 2019-06-01T00:00:00.000Z
   subj: https://api.datacite.org/reports/80169585-58cc-406e-a4be-b8ee84dd63c1
   relation: unique-resolutions-machine | source: datacite-resolution | total: 1
   occurred: 2019-06-01T00:00:00.000Z
```

`subj_id` is the landing page or DOI the event happened on, `obj_id` the
target of a citation or reference, and `relation_type_id` the kind of
relation (`is-referenced-by`, `is-cited-by`, `views`, resolution counts,
and more). Attribute names mirror the upstream hyphenated spelling
(`subj-id`, `relation-type-id`, `source-id`) as snake_case fields.

## Read the breakdowns in the envelope

The response envelope groups the matched events by source, relation type,
and year of occurrence, which answers "how many and of what kind" without
reading the events themselves. The groups sit in `page.meta["meta"]`.

```python
meta = page.meta["meta"]
print(sorted(meta.keys()))
print("sources:", [(entry["id"], entry["count"]) for entry in meta["sources"]][:3])
print("occurred:", [(entry["id"], entry["count"]) for entry in meta["occurred"]][:3])
```

```text
['citation-types', 'occurred', 'page', 'prefixes', 'registrants', 'relation-types', 'sources', 'total', 'total-pages']
sources: [('datacite-related', 14), ('datacite-resolution', 7), ('crossref', 5)]
occurred: [('2026', 1), ('2025', 5), ('2022', 2)]
```

`count()` returns the plain total with a one-record request when the
breakdowns are more than you need.

```python
print(await client.events.count(EventFilters(doi="10.5438/0012")), "events via count()")
```

```text
26 events via count()
```

This DOI draws only resolution and related-identifier events. A heavily
cited article accumulates `is-cited-by` and `is-referenced-by` events
from `crossref` and `datacite-crossref` sources instead.
