---
title: "OpenAlex: Topics"
---

# Topics

`client.topics` talks to the `/topics` endpoint and returns `Topic` models. OpenAlex assigns every work exactly one primary topic, and topics nest in a `subfield > field > domain` hierarchy. Later blocks reuse the `client` from the first block.

```python
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```

```python
topic = await client.topics.get("T10100")
print(topic.id, "|", topic.display_name)
```

```text
https://openalex.org/T10100 | Metaheuristic Optimization Algorithms Research
```

## Search topics

Useful `TopicsFilters` fields: `display_name`, `id`, `subfield.id`, `field.id`, `domain.id`, `works_count` (ints or range strings such as `">1000"`), `display_name.search`, and the keyword filters `keywords.id`, `keywords.search`, `keywords.keyword`, and `keywords.display_name`. The hierarchy ids use their prefixed forms (`fields/17`).

```python
page = await client.topics.search(
    {"field.id": "fields/17"},
    select=["id", "display_name"],
    page_size=2,
)
print(page.total)
for topic in page.results:
    print(topic.display_name)
```

```text
264
Parallel Computing and Optimization Techniques
Research Data Management Practices
```

`topic.siblings` holds the related topics as the live API returns them. To count the works of one topic, use `client.works.count({"topics.id": "T10100"})`. The other shared operations are described in [works](works.md).
