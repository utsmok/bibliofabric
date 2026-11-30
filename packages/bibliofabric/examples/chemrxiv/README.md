# Examples

Plain scripts against the ChemRxiv public API (Cambridge Open Engage). The
API needs no credentials and the client paces itself at one request per
second. The public chemrxiv.org endpoint retired on 2026-01-21 when ChemRxiv
moved to Wiley Research Exchange Preprints, so the scripts pass the
Cambridge Open Engage demo instance, which serves the same API, to the
client's `base_url` argument. Point `BASE_URL` at a live Engage host to run
them there.

Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/chemrxiv/quickstart.py
uv run python packages/bibliofabric/examples/chemrxiv/sync_quickstart.py
```
