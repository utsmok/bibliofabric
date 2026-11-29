"""The sync client: entity lookup, batch lookup, and one ASK query.

Run: uv run python packages/bibliofabric/examples/wikidata/entity_sync.py
"""

from bibliofabric.exceptions import NotFoundError
from bibliofabric.wikidata import WikidataSyncClient


def main() -> None:
    with WikidataSyncClient() as client:
        # Ids are accepted as "Q42", "q42", or the wiki/entity URL forms.
        entity = client.entities.get("https://www.wikidata.org/wiki/Q42")
        print(entity.id, entity.label() or "(no en label)", "-", entity.description())

        # One unknown id makes the API reject the whole batch; it raises
        # NotFoundError, so validate id lists before batching.
        try:
            client.entities.batch_get(["Q42", "Q36600", "Q99999999999"])
        except NotFoundError as error:
            print("batch rejected:", str(error).split(". ")[0])

        # A batch of known ids (fetched in chunks of 50).
        batch = client.entities.batch_get(["Q42", "Q36600"], select=["labels"])
        for entity_id, item in sorted(batch.items()):
            print("batch", entity_id, item.label() or "(no en label)")

        # ASK queries answer through the `boolean` member.
        result = client.sparql.query("ASK { wd:Q42 wdt:P31 wd:Q5 . }")
        print("Douglas Adams is a human:", result.boolean)


if __name__ == "__main__":
    main()
