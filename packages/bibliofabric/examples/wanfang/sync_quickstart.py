"""The same Wanfang search with the generated sync client.

Run: WANFANG_API_KEY=... uv run python packages/bibliofabric/examples/wanfang/sync_quickstart.py
"""

import os

from bibliofabric.wanfang import WanfangSyncClient


def main() -> None:
    api_key = os.environ.get("WANFANG_API_KEY")
    if not api_key:
        raise SystemExit("Set WANFANG_API_KEY to run this example.")
    with WanfangSyncClient(api_key=api_key) as client:
        page = client.works.search(query="乡村振兴 AND 数字治理", page_size=5)
        for work in page.results:
            print(work.year, work.title, f"[{work.venue}]")


if __name__ == "__main__":
    main()
