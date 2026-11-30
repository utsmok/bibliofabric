"""Providers, discovery, and the POST search variant.

Run: uv run python packages/bibliofabric/examples/core/providers_and_discovery.py

Credentials come from the CORE_API_KEY environment variable (or a .env
file).
"""

from pathlib import Path

from bibliofabric.core import CoreSyncClient


def main() -> None:
    with CoreSyncClient() as client:
        providers = client.data_providers.search(query="repository", page_size=5)
        for provider in providers.results:
            print(provider.id, provider.name, provider.software)

        # The POST search carries the same query as a JSON body.
        page = client.outputs.search_post(query="doi:10.1038/*", page_size=5, offset=0)
        print("post search:", page.total, "matches")

        found = client.discovery.find(doi="10.1038/nature12373")
        print("full text:", found.full_text_link, "via", found.source)

        recommendation = client.recommendations.find(
            text="graph neural networks for molecular property prediction",
            limit=5,
        )
        print("recommended:", recommendation.id, recommendation.title)

        dest = Path("output-raw.xml")
        if providers.results:
            provider_id = str(providers.results[0].id)
            outputs = client.data_providers.outputs(provider_id, query="open access")
            print("provider outputs:", outputs.total)
            if outputs.results:
                saved = client.outputs.raw(str(outputs.results[0].id), dest)
                print("saved", saved)


if __name__ == "__main__":
    main()
