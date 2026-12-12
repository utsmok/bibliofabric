# OAPEN examples

Live checks for the `bibliofabric.oapen` client (the OAPEN Library, which also distributes
Big Ten Open Books). Run from the repository
root with `uv run python packages/bibliofabric/examples/oapen/<script>.py`.

- `quickstart.py`: REST search and a read by handle. The REST API gates
  datacenter addresses, so this script needs an allowed address (or an
  `apikey`); from a gated network it raises a 403 error.
- `oaipmh.py`: OAI-PMH harvesting with the `xoai` prefix through the
  shared harvester. Works from any network.
