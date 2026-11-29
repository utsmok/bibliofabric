"""Snippet search: full-text excerpts that match a query.

Snippet search needs an API key with snippet access; the anonymous pool
answers 429. When the configured key is missing or rejected, the example
says so instead of failing.

Run: uv run python packages/bibliofabric/examples/semanticscholar/snippet_search.py
"""

import asyncio

from bibliofabric import AuthError
from bibliofabric.semanticscholar import SemanticScholarClient
from bibliofabric.semanticscholar.config import SemanticScholarSettings


async def main() -> None:
    settings = SemanticScholarSettings()
    if settings.api_key is None or not settings.api_key.get_secret_value().strip():
        print("snippet search needs SEMANTICSCHOLAR_API_KEY; none is configured.")
        return
    async with SemanticScholarClient(settings=settings) as client:
        try:
            result = await client.snippets.search(
                "protein folding",
                select=["snippet.text", "snippet.snippetKind", "score", "paper.title"],
                page_size=5,
            )
        except AuthError as error:
            print(f"the configured key was rejected ({error}); snippet search")
            print("needs a key with snippet access.")
            return
        print("retrieval version:", result.retrieval_version)
        for match in result.data:
            paper = match.paper
            snippet = match.snippet
            if match.score is not None:
                print(f"  score: {match.score:.3f}")
            if paper is not None:
                print("  paper:", paper.title)
            if snippet is not None:
                print(f"  [{snippet.snippet_kind}] {snippet.text}")


if __name__ == "__main__":
    asyncio.run(main())
