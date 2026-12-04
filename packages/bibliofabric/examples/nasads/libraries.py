"""List your ADS libraries and read one back with its documents.

Run: uv run python packages/bibliofabric/examples/nasads/libraries.py

Reads the token from NASADS_API_TOKEN (a .env file works). Get one at
https://ui.adsabs.harvard.edu/user/settings/token.
"""

import asyncio

from bibliofabric.nasads import NasAdsClient


async def main() -> None:
    async with NasAdsClient() as client:
        libraries = await client.libraries.list(sort="date_created", order="desc")
        print(f"{libraries.count} libraries")
        for library in libraries.libraries:
            print(library.id, library.name, f"({library.num_documents} documents)")

        if not libraries.libraries:
            return

        # Read the first library back, one page of documents at a time.
        library_id = libraries.libraries[0].id
        start = 0
        while True:
            contents = await client.libraries.get(library_id, start=start, rows=25)
            for bibcode in contents.documents:
                print(bibcode)
            start += len(contents.documents)
            if start >= contents.metadata.num_documents or not contents.documents:
                break

        # A public library is readable by any authenticated user through the
        # same route; pass its id as shown in the ADS interface URL.
        # await client.libraries.get("PUBLIC_LIBRARY_ID")


if __name__ == "__main__":
    asyncio.run(main())
