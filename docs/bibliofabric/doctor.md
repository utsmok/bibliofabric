---
title: Doctor
---

# Doctor

`python -m bibliofabric.doctor` reports which credentials every client in the
package has. With `--live`, it sends a request to each client and reports
whether the call works.

The command reads the environment and the `.env` file in the working
directory, the same way a client does. It never prints a credential value.

## The table

Without `--live`, the table has one row for each client, sorted by module.

| Column | Content |
|---|---|
| `client` | The module name, for example `openalex`. |
| `class` | The client class, for example `OpenAlexClient`. |
| `settings prefix` | The environment prefix of the settings, for example `OPENALEX_`. |
| `credentials` | Each credential of the settings, shown as `NAME set` or `NAME unset`. The cell is `none` when the settings have no credential field. When a settings value is invalid, the cell starts with `invalid:` and gives the reason. |

A field of the settings is a credential when its type is `SecretStr`, or when
its name contains `key`, `token`, `secret` or `password` and does not end in
`_url`. `mailto` is not a credential.

## Options

| Option | Effect |
|---|---|
| `--live` | Send a request to each client and add the columns `status`, `milliseconds` and `detail`. |
| `--only openalex,crossref` | Check only the listed clients. |
| `--json` | Print a JSON array, not a table. |

Each object of the array has the keys `client`, `class`, `prefix` and
`credentials`. `credentials` maps each environment variable to `true` or
`false`. With `--live`, the object also has `status`, `milliseconds` and
`detail`. An object with an invalid settings value also has `problem`, the
reason.

## The request

In a live run, each client gets its cheapest call: a search with a short
query and page size 1, a `count()`, or a `get` of one fixed record id. The
call has no retries and a timeout of 15 seconds.

## Statuses

In a live run, `status` is one of these values.

| Status | Meaning |
|---|---|
| `ok` | The call returned. |
| `not-configured` | The client raised a `ConfigurationError`, possibly while it was built, or one of its settings values is invalid. |
| `auth` | The client raised an `AuthError`, for example for a 401 or a 403. |
| `rate-limit` | The client raised a `RateLimitError`. |
| `quota` | The client raised a `QuotaExhaustedError`. |
| `network` | The client raised a `NetworkError` or a timeout. |
| `upstream` | The client raised an `APIError` with status 500 or above. |
| `rejected` | The client raised any other `APIError`, for example for a 400, a 404 or a 410. |
| `changed` | The response failed to parse. The client raised a `ValidationError`, or an `APIError` because a success body had the wrong shape. |
| `error` | The client raised any other exception. |

`detail` holds the message of the exception and is empty for `ok`.
`milliseconds` is the time from the start of building the client to the
answer.

## Exit code

Without `--live`, the exit code is 0. With `--live`, the exit code is 0 when
every status is `ok`, and 1 otherwise.

## Example

```bash
uv run python -m bibliofabric.doctor --live --only crossref,openalex
```

```text
client    class           settings prefix  credentials                status  milliseconds  detail
------------------------------------------------------------------------------------------
crossref  CrossrefClient  CROSSREF_        CROSSREF_PLUS_TOKEN unset  ok      3257
openalex  OpenAlexClient  OPENALEX_        OPENALEX_API_KEY set       ok      658
```

Both clients answered, so the run exits with 0.
