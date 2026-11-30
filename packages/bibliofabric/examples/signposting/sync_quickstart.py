"""Signposting of a landing page with the generated sync client.

Run: uv run python packages/bibliofabric/examples/signposting/sync_quickstart.py
"""

from bibliofabric.signposting import SignpostingSyncClient


def main() -> None:
    with SignpostingSyncClient() as client:
        result = client.resolve_doi("10.5281/zenodo.1238808")
        print("landing page:", result.url, "status", result.status)
        print("cite-as:", [link.href for link in result.cite_as])
        print("first metadata format:", result.describedby[0].media_type)
        if result.linkset is not None:
            describes = result.linkset.groups[-1].describes
            print("linkset describes:", [link.href for link in describes])


if __name__ == "__main__":
    main()
