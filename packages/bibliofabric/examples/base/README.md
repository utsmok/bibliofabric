# Examples

Plain scripts against the live BASE HTTP interface. The interface is
credential-gated: it answers only whitelisted IPs or requests with an
`apikey` parameter. Put the key in a `.env` file as `BASE_API_KEY=...`;
register for access through the contact form on the
[BASE developer page](https://www.base-search.net/about/en/about_develop.php).

```bash
uv run python packages/bibliofabric/examples/base/quickstart.py
uv run python packages/bibliofabric/examples/base/repositories.py
```

The optional `BASE_MAX_REQUESTS_PER_SECOND`, `BASE_MAX_CONCURRENCY`, and
`BASE_TIMEOUT` environment variables set the request behavior. The default
pace is the documented limit of one request per second. Use of the
interface is limited to non-commercial purposes.
