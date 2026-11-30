# Examples

Plain scripts against the current API. The ClinicalTrials.gov API needs no
credentials. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/clinicaltrials/quickstart.py
uv run python packages/bibliofabric/examples/clinicaltrials/stats_and_harvest.py
```

- `quickstart.py` fetches one study, runs a structured search, and reads the API version.
- `stats_and_harvest.py` reads the `/stats` routes, counts and harvests a bounded result set with the sync client, and downloads a small CSV.

Requests are paced at one every 2 seconds by default, so a full run of the
harvest example takes a few seconds.
