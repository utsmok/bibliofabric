"""The sync client must not start or touch an event loop.

Lives outside ``_async/`` on purpose: the root ``conftest.py`` does not
generate a sync twin of this file.
"""

import asyncio

from bibliofabric.identifiersdotorg import IdentifiersDotOrgSyncClient

from .conftest import hal_page, load_fixture


def test_sync_client_works_inside_a_running_loop(httpx_mock, settings):
    async def scenario():
        loop = asyncio.get_running_loop()
        with IdentifiersDotOrgSyncClient(settings=settings) as client:
            page = client.namespaces.search(page=0, page_size=1)
            assert page.total == 0
            usage = client.namespace_usage("4dn")
            assert usage.nb_visits == 133
        assert loop is asyncio.get_running_loop()

    # httpx_mock answers in registration order: the search response first.
    httpx_mock.add_response(json=hal_page("namespaces", [], total=0))
    httpx_mock.add_response(json=load_fixture("namespace_usage.json"))
    asyncio.run(scenario())
    urls = [str(request.url) for request in httpx_mock.get_requests()]
    assert any("/statistics/namespace/4dn" in url for url in urls)
