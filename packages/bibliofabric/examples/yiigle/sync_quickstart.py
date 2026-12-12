"""The same Yiigle search with the generated sync client.

Run: uv run python packages/bibliofabric/examples/yiigle/sync_quickstart.py
"""

from bibliofabric.yiigle import YiigleSyncClient


def main() -> None:
    with YiigleSyncClient() as client:
        page = client.works.search(query="全科医学 培训", page_size=5)
        for article in page.results:
            print(article.pub_year, article.title, f"[{article.journal}]")


if __name__ == "__main__":
    main()
