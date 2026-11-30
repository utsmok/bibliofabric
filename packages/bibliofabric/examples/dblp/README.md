# Examples

Plain scripts against the DBLP search API. Every route is public, so no
credentials are needed; the client paces itself at the one request per
second that DBLP asks for. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/dblp/quickstart.py
uv run python packages/bibliofabric/examples/dblp/sync_quickstart.py
```

DBLP fronts its servers with an Anubis proof-of-work challenge for first
contact, and the client does not solve challenges. Solve it once in a
browser at https://dblp.org, export the issued
`dblp_org-auth-8702d140` value as `DBLP_ANUBIS_COOKIE`, and the
scripts pass it through a pre-warmed `http_client=`; without the cookie the
first call returns the challenge page instead of JSON. See
`docs/dblp/upstream-quirks.md`.
