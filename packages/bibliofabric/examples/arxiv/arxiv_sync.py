"""The sync client: batch lookups by id in three common spellings.

Run: uv run python packages/bibliofabric/examples/arxiv/arxiv_sync.py

ArxivSyncClient has the same methods as ArxivClient without ``await``.
batch_get() accepts bare ids (``1706.03762``), prefixed ids
(``arXiv:2005.14165``), and abstract-page URLs, and keys the result by the
id you passed.
"""

from bibliofabric.arxiv import ArxivSyncClient


def main() -> None:
    with ArxivSyncClient() as client:
        found = client.query.batch_get(
            [
                "1706.03762",  # bare id
                "arXiv:2005.14165",  # prefixed id
                "https://arxiv.org/abs/1810.04805v2",  # URL with a version
                "2501.00001",  # not a real id; absent from the result
            ]
        )
        for id, paper in found.items():
            print(id, "->", paper.versioned_id, (paper.title or "")[:60])

        total = client.query.count(query="cat:cs.CL AND au:bengio")
        print(f"cs.CL papers by Bengio: {total}")


if __name__ == "__main__":
    main()
