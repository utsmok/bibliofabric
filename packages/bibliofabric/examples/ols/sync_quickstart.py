"""The same lookups with the generated sync client.

Run: uv run python packages/bibliofabric/examples/ols/sync_quickstart.py
"""

from bibliofabric.ols import OlsSyncClient


def main() -> None:
    with OlsSyncClient() as client:
        page = client.search("diabetes mellitus", ontology="efo", rows=5)
        print("search hits:", page.total)
        for term in page:
            print(" ", term.obo_id, term.label)

        terms = client.select("alzheimer", ontology="efo", rows=3)
        print("select suggestions:")
        for term in terms:
            print(" ", term.short_form, term.label)

        term = client.terms.get("efo", "http://www.ebi.ac.uk/efo/EFO_1001503")
        print(term.iri)
        print("  synonyms:", ", ".join(term.synonyms[:3]), "...")


if __name__ == "__main__":
    main()
