# Snippets and patents

Snippets and patents live on the graph base URL alongside papers and authors. Later blocks on this page reuse the `client` created here.

```python
import asyncio

from bibliofabric.semanticscholar import SemanticScholarClient

client = SemanticScholarClient()
```

## Snippet search

`client.snippets.search()` talks to `/snippet/search`. Snippets are excerpts of roughly 500 words drawn from a paper's title, abstract, and body text. The route needs an API key with snippet access; keyless requests answer 429 from the anonymous pool, so this page shows the call and no output:

```python
result = await client.snippets.search("protein folding", fields=["text"], limit=10)
for match in result.data:
    print(match.score, match.snippet.text[:60])
```

The default limit is 10 and the API maximum is 1000. Each `SnippetMatch` carries the `score`, the `snippet` (with `snippetKind` and `annotations` such as `sentences` and `refMentions`), and a minimal paper record on `match.paper`. `params` adds query parameters the method does not name, such as `paperIds`, `authors`, `year`, or `venue`.

## Get one patent

`client.patents.get()` fetches one patent by its UCID. Without `fields` the answer holds `ucid` and `title`; `claims` is served by this route only:

```python
patent = await client.patents.get("US10296086B2", fields=["title", "abstract"])
print(patent.ucid, "|", patent.title[:50])
```

```text
US10296086B2 | Dynamic gloves to convey sense of touch and movement for vir
```

## Search patents

`search()` searches patents by plain-text query, ranked by BM25 relevance. A page holds at most 100 patents, and `claims` is not served here:

```python
page = await client.patents.search("neural network", fields=["title"], limit=5)
print(page.total, len(page.results), page.results[0].title[:30])
```

```text
191339 5 Neural modeler of audio systems
```

`page.next_cursor` is the next offset as a string, or `None` on the last page.

## Patents that cite a paper

`outbound_citations(paper_id)` returns the patents that cite one paper; the id takes the paper id forms (`DOI:`, `CorpusId:`, a bare S2 id, and so on). A paper that no patent cites answers HTTP 404, which raises `NotFoundError`:

```python
citations = await client.patents.outbound_citations(
    "CorpusId:4314121", fields=["title"], limit=5
)
print(citations.total, [p.title[:30] for p in citations.data[:2]])
```

```text
9 ['Nanometer scale quantum thermo', 'Systems, apparatuses, and meth']
```

The `Patent` model declares the documented fields (`applicationUcids`, `cpcCodes`, `claims`, `citedUcids`, `filingDate`, `publicationDate`, and more) and keeps unknown fields in `model_extra`.

## Where to go next

- [Papers](papers.md) for the paper id forms.
- [Upstream quirks](upstream-quirks.md) for what the patent routes served keyless.
