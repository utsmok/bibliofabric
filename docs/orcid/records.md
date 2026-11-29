# Records

The record summary route (`GET /{orcid}/record`) returns everything
public in one document: the ORCID identifier, preferences, history, the
person section, and the activities summary. `client.record.get()`
validates it into `OrcidRecord`. The snippets of this page run top to
bottom with top-level `await`, and the first block creates the `client`
every later block reuses.

## Get a record

Every iD spelling works: the `https://orcid.org/` URL, the compact
16-digit form, and the bare hyphenated iD all normalize to the same
record.

```python
from bibliofabric.orcid import OrcidClient

client = OrcidClient()

for value in (
    "https://orcid.org/0000-0002-1694-233X",
    "000000021694233X",
    "0000-0002-1694-233X",
):
    record = await client.record.get(value)
    print(record.orcid_identifier.path, "accepted:", value)

print("claimed:", record.history.claimed)
```

```text
0000-0002-1694-233X accepted: https://orcid.org/0000-0002-1694-233X
0000-0002-1694-233X accepted: 000000021694233X
0000-0002-1694-233X accepted: 0000-0002-1694-233X
claimed: True
```

`exists(orcid)` sends `GET` and returns `False` on 404.

## Read the sections

`record.person` holds the full person section and
`record.activities_summary` holds every activity section as it stood with
the record. A section the record does not use is `None`. For fresh data,
fetch the sections through `client.person` and `client.activities`,
which hit their own routes; see [Person](person.md) and
[Activities](activities.md).

ORCID wraps almost every scalar as `{"value": ...}`. The models expose
wrapped text through the `text` property, and the module-level `text()`
helper accepts any wrapper or `None`. Dates validate into `FuzzyDate`,
whose `iso()` returns `2020`, `2020-06`, or `2020-06-15` depending on
the parts the record carries; a date with a year and a day but no month
answers the year alone.

```python
from bibliofabric.orcid import text

name = record.person.name
print(name.credit_name)  # TextValue model or None
print(text(name.credit_name))  # None-safe: unwraps or answers None
```

This record has no credit name, so the first line prints the model's
`None` and the helper answers `None` instead of raising.

## Get the XML representation

The API answers XML for the same route with `Accept: application/xml`
(and with no `Accept` header at all). `representation(orcid)` returns
that body as text.

```python
xml = await client.record.representation("0000-0002-1694-233X")
print(xml[:120].replace("\n", " "))
```

```text
<?xml version="1.0" encoding="UTF-8" standalone="yes"?> <recor
```

`application/ld+json` answers 406 on the public API (verified
2026-11-27), so no JSON-LD method exists.
