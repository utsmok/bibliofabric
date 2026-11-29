"""The generated sync twin of quickstart.py: the same calls without asyncio.

``RorSyncClient`` is generated from the async client and exposes the same
methods. The ROR API needs no credentials.

Run: uv run python packages/bibliofabric/examples/ror/sync_quickstart.py
"""

from bibliofabric.ror import OrganizationFilters, RorSyncClient


def main() -> None:
    with RorSyncClient() as client:
        # get accepts the bare id, https://ror.org/<id>, or ror.org/<id>.
        organization = client.organizations.get("https://ror.org/006hf6230")
        print(organization.id, organization.display_name)

        page = client.organizations.search(
            OrganizationFilters(country_code="NL", types="education"),
            query="twente",
        )
        for organization in page.results:
            print(organization.id, organization.display_name, organization.types)

        for organization in client.organizations.iterate({"types": "funder"}, limit=5):
            print("iterated", organization.id, organization.display_name)


if __name__ == "__main__":
    main()
