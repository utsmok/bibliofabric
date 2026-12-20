# What the monitor does not check

The monitor sends each API six standard bad requests and a set of probes
for documented quirks, and compares every run with the previous one. Some
parts of the contract stay outside its view:

- Authentication beyond presence. Probes run with the configured
  credentials, but the monitor never exercises token refresh, expiry, or
  scoped permissions.
- Model coverage. Record fields are not diffed against the published
  spec; a new required field on an upstream record surfaces only when the
  client rejects the record.
- Server-side paging. OAI-PMH resumption tokens and SRU `startRecord` are
  not followed, so pages behind them go unchecked.
- Write operations. Every probe reads.
- Client features outside the probes: retries configured in the client,
  concurrency limits, and export helpers are not exercised.

Known gaps in the probe coverage itself are listed in the
[monitor package README](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric-monitor/README.md#backlog)
and worked on there.
