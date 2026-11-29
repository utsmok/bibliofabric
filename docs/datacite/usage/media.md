---
title: "DataCite: Routes bibliofabric does not wrap"
---

# Routes bibliofabric does not wrap

Several DataCite routes answer 404 or 401 for anonymous callers, and the
`bibliofabric.datacite` client wraps only the routes that public reads can
serve. This page records what stays out and where to read the data
instead, verified against the live API in November 2026.

## Media

The media route (`/dois/{id}/media`) lists and stores the content URLs
behind a DOI. Anonymous requests get 404, and with the JSON:API accept
header the answer is an empty `data: []`, which makes the route useless
without a login. The DOI record itself already carries the public URLs in
`contentUrl` and `url`, which covers most read needs.

## Per-DOI usage statistics

The routes `/dois/{id}/views` and `/dois/{id}/downloads` do not exist in
the REST API; they return 404. Counts live in the DOI attributes instead:
`viewCount`, `downloadCount`, and `citationCount` arrive with every
record, and `params={"detail": "true"}` adds the monthly `*OverTime`
series. The [events](events.md) resource holds the same numbers as events
with `relation-type-id` values such as `views` and `downloads`. Full
monthly reports use the separate
[Usage Reports API](https://support.datacite.org/docs/usage-reports-api),
which is login-only.

## URL resolution

The route `/dois/{id}/url` belongs to the login-only MDS API, not the
REST API, and returns 404 anonymously. Read the `url` attribute of a
`DataCiteDoi` instead.

## DOI writes

Creating, updating, deleting, and publishing DOIs needs DataCite account
credentials and the write endpoints of the MDS or REST API. The client
covers reads only, because public credentials cannot exercise the write
routes.

## Login-only reads

Reading `registered` and `draft` DOI states needs a login, so anonymous
users see `findable` records only through the client. The public
statistics routes (`/clients/totals`, `/providers/totals`,
`/prefixes/totals` with a client id) need no login and are wrapped as the
`totals()` helpers; see the [clients](clients.md#production-statistics),
[providers](providers.md#production-statistics), and
[prefixes](prefixes.md#production-statistics) pages.
