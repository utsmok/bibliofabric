---
title: "DataCite: GraphQL"
---

# GraphQL

The `graphql` resource sends queries to the public GraphQL API of DataCite
at `https://api.datacite.org/graphql`. The schema covers the same records
as the REST routes (works, persons, organizations, repositories, funders,
prefixes, and events) and the connections between them, so one query can
fetch a work together with its creators, its repository, and its citing
works. Queries need no login.

DataCite retires the GraphQL API in July 2027 and asks its users to move
to the REST API, so prefer the REST resources for new code. The snippets
of this page run top to bottom with top-level `await`, and the first
block creates the `client` every later block reuses.

## Run one query

`query()` posts the query with variables and returns the `data` object as
plain dictionaries and lists. The client does not validate the answer.
The `id` argument of a work is its DOI as a URL
(`https://doi.org/10.5438/0012`).

```python
from bibliofabric.datacite import DataCiteClient

QUERY = """
query($id: ID!) {
  work(id: $id) {
    doi
    titles { title }
    creators { name }
    publicationYear
    citationCount
    repository { uid name }
  }
}
"""

client = DataCiteClient()

data = await client.graphql.query(QUERY, {"id": "https://doi.org/10.5438/0012"})
work = data["work"]
print(work["doi"], "| cited", work["citationCount"])
print("creators:", [creator["name"] for creator in work["creators"]])
print("repository:", work["repository"]["uid"], work["repository"]["name"])
```

```text
10.5438/0012 | cited 10
creators: ['DataCite Metadata Working Group']
repository: g69c34 DataCite
```

## Page through works

List fields such as `works` take a `query` and a `first` page size, and
return `totalCount`, `nodes`, and a `pageInfo` block whose `endCursor`
feeds the `after` argument of the next call.

```python
data = await client.graphql.query(
    """
    {
      works(query: "metadata schema", first: 3) {
        totalCount
        nodes { doi publicationYear }
        pageInfo { hasNextPage endCursor }
      }
    }
    """
)
works = data["works"]
print(works["totalCount"], "works match 'metadata schema'")
for node in works["nodes"]:
    print("   ", node["doi"], node["publicationYear"])
print(
    "hasNextPage:",
    works["pageInfo"]["hasNextPage"],
    "cursor set:",
    bool(works["pageInfo"]["endCursor"]),
)
```

```text
10276 works match 'metadata schema'
    10.5438/0001 2011
    10.5438/0002 2011
    10.5438/0003 2011
hasNextPage: True cursor set: True
```

Pass the cursor back as `works(query: ..., first: 3, after: "...")` to
read the next page.

## Discover the schema

Introspection is open, so that you can list the fields of the `Query`
type and their arguments instead of guessing.

```python
schema = await client.graphql.query("{ __schema { queryType { fields { name } } } }")
names = [field["name"] for field in schema["__schema"]["queryType"]["fields"]]
print(len(names), "Query fields, e.g.", names[:5])
```

```text
69 Query fields, e.g. ['actor', 'actors', 'audiovisual', 'audiovisuals', 'book']
```

## Handle errors

DataCite reports a rejected query (an unknown field, a wrong argument
type) with status 400, and a field that fails (a record that does not
exist) with status 200 plus an `errors` list. Both raise `APIError`, whose
`body` holds DataCite's answer with every error message and its `path`.

```python
try:
    await client.graphql.query('{ work(id: "10.5438/0012") { noSuchField } }')
except Exception as error:
    print(type(error).__name__, "-", str(error)[:100])
```

```text
APIError - API request failed with status 400 (status: 400, URL: https://api.datacite.org/graphql): {"errors":[{"message":"Cannot q
```

## Mutations need a token

The schema lists three mutations (`createClaim`, `deleteClaim`, and
`updateUserProfile`) that need a bearer token, and the client does not
send credentials. Use the REST API of DataCite directly when you need
them.
