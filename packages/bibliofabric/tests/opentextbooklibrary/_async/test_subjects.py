"""The subjects resource: full-list search and the unsupported operations."""

import pytest

from bibliofabric import ConfigurationError

from ..conftest import load_fixture


async def test_search_returns_every_subject_in_one_page(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("subjects.json"))
    page = await client.subjects.search()
    assert page.total is None  # the route has no links object
    assert page.page is None  # the route has no paging
    assert len(page.results) == 2
    assert page.results[0].child_subjects


async def test_get_count_and_batch_get_are_unsupported(client):
    with pytest.raises(ConfigurationError, match="does not support get"):
        await client.subjects.get(2)
    with pytest.raises(ConfigurationError, match="does not support count"):
        await client.subjects.count()
    with pytest.raises(ConfigurationError, match="does not support batch_get"):
        await client.subjects.batch_get(["2"])
