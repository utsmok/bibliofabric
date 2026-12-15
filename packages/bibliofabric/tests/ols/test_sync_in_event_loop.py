"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.ols import OlsSyncClient

from .conftest import load_fixture


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(json=load_fixture("search.json"))
    httpx_mock.add_response(json=load_fixture("term.json"))

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with OlsSyncClient(settings=settings) as client:
            page = client.search("diabetes mellitus")
            term = client.terms.get("efo", "http://www.ebi.ac.uk/efo/EFO_1001503")
        return page.results[0].label, term.label

    search_label, term_label = asyncio.run(main())
    assert search_label == "Diabetes mellitus"
    assert term_label == "type II diabetes mellitus with acanthosis nigricans"
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths[0] == "/ols4/api/search"
