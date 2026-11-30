"""Iteration paging through offset windows."""

import json


async def test_iterate_walks_offset_pages_without_duplicates(client, httpx_mock):
    page_one = {
        "meta": {"total": 3, "offset": 0, "limit": 2},
        "results": [
            {"appl_id": 1, "fiscal_year": 2023},
            {"appl_id": 2, "fiscal_year": 2023},
        ],
    }
    page_two = {
        "meta": {"total": 3, "offset": 2, "limit": 2},
        "results": [{"appl_id": 3, "fiscal_year": 2023}],
    }
    httpx_mock.add_response(json=page_one)
    httpx_mock.add_response(json=page_two)
    ids = [project.appl_id async for project in client.projects.iterate(page_size=2)]
    assert ids == [1, 2, 3]
    bodies = [json.loads(request.read()) for request in httpx_mock.get_requests()]
    assert [b["offset"] for b in bodies] == [0, 2]
    assert [b["limit"] for b in bodies] == [2, 2]
