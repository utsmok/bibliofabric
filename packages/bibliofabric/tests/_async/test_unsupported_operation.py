"""``unsupported_operation`` marks inherited entry points a route cannot serve."""

from typing import Any, ClassVar, cast

import pytest
from pydantic import BaseModel

from bibliofabric import (
    BaseApiClient,
    ConfigurationError,
    ResourceClient,
    unsupported_operation,
)
from bibliofabric.paging import QueryDialect


class _Item(BaseModel):
    id: str = ""


class _ReadOnly(ResourceClient[_Item]):
    path = "items"
    model = _Item
    dialect: ClassVar[QueryDialect]
    batch_size = 0
    search = unsupported_operation("search")
    count = unsupported_operation("count")


class _NoHttp:
    """Client stand-in whose every attribute access fails."""

    def __getattr__(self, name: str) -> Any:
        raise AssertionError(f"the client was touched: {name}")


def test_unsupported_operation_raises_before_touching_the_client():
    resource = _ReadOnly(cast(BaseApiClient, _NoHttp()))
    with pytest.raises(
        ConfigurationError, match=r"_ReadOnly does not support search\(\)"
    ):
        resource.search({"a": 1}, query="x", sort="id", page=2)
    with pytest.raises(
        ConfigurationError, match=r"_ReadOnly does not support count\(\)"
    ):
        resource.count()


async def test_batch_size_zero_disables_batch_get():
    resource = _ReadOnly(cast(BaseApiClient, _NoHttp()))
    with pytest.raises(ConfigurationError, match=r"batch_get is disabled"):
        await resource.batch_get(["1"])


async def test_batch_size_zero_ignores_an_explicit_batch_size():
    resource = _ReadOnly(cast(BaseApiClient, _NoHttp()))
    with pytest.raises(ConfigurationError, match=r"Call get\(\) per id"):
        await resource.batch_get(["1"], batch_size=5)


def test_unsupported_operation_names_the_replacement():
    class _Hinted(_ReadOnly):
        first = unsupported_operation("first", use="client.search.first()")

    resource = _Hinted(cast(BaseApiClient, _NoHttp()))
    with pytest.raises(
        ConfigurationError, match=r"Use client\.search\.first\(\) instead\."
    ):
        resource.first()


async def test_batch_get_rejects_a_bare_string():
    class _Batchable(_ReadOnly):
        batch_size = 50

    resource = _Batchable(cast(BaseApiClient, _NoHttp()))
    with pytest.raises(ConfigurationError, match=r"not a single string"):
        await resource.batch_get("W123")
