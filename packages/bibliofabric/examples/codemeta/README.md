# Examples

Plain scripts for the `bibliofabric.codemeta` parsers. They run offline:
the parsers read local files only, so there are no credentials and no
network calls.

```bash
uv run python packages/bibliofabric/examples/codemeta/quickstart.py
uv run python packages/bibliofabric/examples/codemeta/quickstart.py /path/to/repo
```

`quickstart.py` without arguments parses two bundled test fixtures (a
`codemeta.json` and a `CITATION.cff` from public repositories) and prints a
summary of each. With a directory argument it parses that directory's
`codemeta.json` and `CITATION.cff`, the two files a software repository
carries.
