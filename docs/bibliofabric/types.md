---
title: Types
---

# Types

`bibliofabric.types` provides annotated pydantic types for tolerant field
validation. All three use `BeforeValidator`, so coercion happens before core
validation and defaults still apply when the API omits the field.

```python
from pydantic import BaseModel

from bibliofabric import SafeInt, SafeList, SafeStr


class Container(BaseModel):
    name: SafeStr = ""
    keywords: SafeList[str] = []
    retries: SafeInt = 0
```

- `SafeStr` coerces `None` to `""`.
- `SafeList` coerces `None` to `[]`, strips null entries, and wraps a scalar
  string into a single-element list instead of a character list.
- `SafeInt` coerces `None` to `0`.

## API reference

::: bibliofabric.types
