"""The sync client: record, person details, and search without asyncio.

``OrcidSyncClient`` is generated from the async client and exposes the
same resources. It never starts an event loop, so it also works inside a
running loop, in Jupyter, and in threads.

Run: uv run python packages/bibliofabric/examples/orcid/sync_quickstart.py
"""

from bibliofabric.orcid import OrcidSyncClient

RECORD = "0000-0002-1694-233X"


def main() -> None:
    with OrcidSyncClient() as client:
        record = client.records.get(RECORD)
        print("claimed:", record.history.claimed if record.history else None)

        details = client.person.personal_details(RECORD)
        if details is not None and details.name is not None:
            name = details.name
            given = name.given_names.text if name.given_names else None
            family = name.family_name.text if name.family_name else None
            print("person:", given, family)

        page = client.records.expanded_search(query="family-name:Kucsko", page_size=5)
        print(f"expanded search num-found: {page.total}")
        for result in page.results:
            print(" ", result.orcid_id, result.given_names, result.family_names)

        found = client.records.first(query="Turing")
        if found is not None and found.orcid_identifier is not None:
            print("first Turing match:", found.orcid_identifier.path)


if __name__ == "__main__":
    main()
