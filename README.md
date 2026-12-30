# AppstoreSpy API

Google Play and App Store market intelligence over a REST API: app metadata, reviews,
rankings, download and revenue estimates, developer lookup, keyword suggestions and
LiveOps events, across 13 million apps and 100 countries.

This repository holds the things that are easier to read than to describe: runnable
examples, a Postman collection, and the ruleset the contract is linted against.

| | |
|---|---|
| Base URL | `https://api.appstorespy.com/v1` |
| Contract | [openapi.json](https://api.appstorespy.com/openapi.json) (OpenAPI 3.1) |
| Reference | [/docs](https://api.appstorespy.com/docs) |
| MCP server | `https://api.appstorespy.com/mcp` |
| Changelog | [/changelog](https://api.appstorespy.com/changelog) |
| Status | [/status](https://api.appstorespy.com/status) |
| Deprecation policy | [/deprecation-policy](https://api.appstorespy.com/deprecation-policy) |
| Keys | [appstorespy.com/profile/api](https://appstorespy.com/profile/api) |

## Authentication

Every call carries your key in the `API-KEY` header. The MCP server takes the same key, in `API-KEY` or as `Authorization: Bearer <key>`.

```bash
curl -H 'API-KEY: YOUR_KEY' \
     'https://api.appstorespy.com/v1/play/apps/com.twitter.android?fields=name,downloads'
```

### Your keys

Create, rename and revoke keys at [appstorespy.com/profile/api](https://appstorespy.com/profile/api).

- A key looks like `asp_live_` followed by 36 letters and digits. The page lists keys by that prefix and the first 8 characters after it; the full key is shown once, when you create it, so copy it then
- Older keys are 40 lowercase hex characters. The ones listed on the page as "Default key" keep working; an older key that is not listed there will stop working, so create a new key in its place
- You can hold up to 10 active keys, one per integration, so a key can be revoked without touching the others
- A key never expires unless you pick an expiry when creating it (30 days, 90 days or 1 year); an expiry cannot be extended later
- Revoking takes effect on the next call and cannot be undone
- The page shows when each key was last used, to the minute

### Rotating a key without downtime

1. Create a new key
2. Deploy it to your integration
3. Revoke the old key once the new one shows a recent "last used"

### When a key is refused

| Answer | Meaning |
|---|---|
| `401 Malformed API key.` | The value is not a well-formed key: usually a copy-paste error, a missing or extra character |
| `401 Wrong key` | No active key matches: unknown, revoked or expired |
| `401 Not authenticated` | The `API-KEY` header is missing |
| `402` | The credit balance does not cover the call, or the paid subscription is not active: the body says which |
| `403` | The endpoint is not in your plan; the body names the plan it needs |

## Pricing

Calls cost credits from your plan's monthly allowance. Every price has a unit: most
operations cost their price once per call, and two things are priced per app instead.

| What | Unit | Price | Limits |
|---|---|---|---|
| `GET /{store}/estimates` | app: each distinct id in `id` | 1 credit | at most 100 ids and 12 months per request |
| `include=metrics` on `GET /{store}/apps`, `GET /{store}/apps/{id}`, `POST /{store}/apps/query`, `POST /{store}/apps/similar` | app: each app in the response, on top of the call | 1 credit | |
| every other operation | call | its own price | |

So estimates for three apps cost 3 credits, and a search returning 20 apps with
`include=metrics` costs the call's price plus 20. A request over 100 ids or 12 months
answers `422` and costs nothing. `include=metrics` adds the computed figures
(`downloads*`, `revenue*`, `top_countries_*`) on top of `fields`.

[/pricing.json](https://api.appstorespy.com/v1/pricing.json) is the source of truth: each
operation's `unit` (`call` or `app`), its price by plan, and under `groups` the per-app
price of a group such as `include=metrics`. The contract carries the same on each
operation as `x-cost-credits` and `x-cost-unit`. The `X-Cost` response header says what a
call was charged.

```bash
curl -s -H 'API-KEY: YOUR_KEY' \
  'https://api.appstorespy.com/v1/play/estimates?id=com.twitter.android,com.whatsapp'
# X-Cost: 2
```

## The one thing that catches people out

`fields` exists on two surfaces and they do not accept the same names.

| Surface | `fields` shape | Accepts |
|---|---|---|
| `POST /{store}/apps/query` | array of strings | everything, including the windowed aggregates |
| `GET /{store}/apps`, `GET /{store}/apps/{id}` | comma-separated string | everything **except** the windowed aggregates |

The windowed aggregates are `downloads_month`, `downloads_lifetime`, `downloads_daily`,
`downloads_exact`, `downloads_mark`, `revenue_month` and `revenue_lifetime`. On the GET
surface the equivalents are `downloads` and `revenue`, and asking for a windowed one
returns `400 {"detail": "Wrong field - downloads_month"}`. The
[yearly figures](#yearly-installs-and-downloads) are not among them: GET responses carry
them too.

A few names are Google Play only on the GET surface: `installs`, `installs_exact` and
`review_count`.

## Two more pairs worth knowing

- `rating_avg` is the mean rating across all storefronts; `rating_value` is the mean in
  the country you asked for.
- `downloads_mark` is the install bracket Google Play displays (100, 500, 1000, …);
  `downloads_exact` is a reported number.

## Daily installs and the website chart

`GET /play/apps/{id}/installs_daily` returns `ipd`, a per-day figure derived from the
cumulative install total: each increase is spread evenly over the days since the total
last changed, so a collection gap becomes a plateau rather than a one-day spike.

Those are raw values. The Daily Installs chart on the website smooths them for
readability, so a given day will not match. Pass `smooth=true` to get the chart's series
instead: a centered, triangular-weighted 9-day moving average, weights 1,2,3,4,5,4,3,2,1,
renormalised over the days that have data. The API pads the window with days either side
of `start`/`end`, while the chart smooths only the 30 days it draws, so the first and last
days of a range can still differ slightly.

`start` defaults to the 30 days ending at `end`, and `end` defaults to the newest data.

## Yearly installs and downloads

Apps and developers carry yearly totals next to the monthly ones:

| Field | Window | Store |
|---|---|---|
| `downloads_12m` | the 12 calendar months ending last month | both |
| `downloads_ytd` | January through last month | both |
| `downloads_prev_year` | the last calendar year | both |
| `installs_12m` | the 365 days ending today | Google Play |
| `installs_ytd` | January 1 to today | Google Play |
| `installs_prev_year` | December 31 to December 31 of last year | Google Play |

The downloads figures are a number of downloads, not thousands: unlike a `downloads_month`
filter, `{"gte": 1000000}` on `downloads_12m` means a million. They sum monthly estimates,
so they stop at last month. The installs figures are a number of installs; `installs_12m`
is counted from the daily exact installs. The App Store holds no yearly installs, and on
`POST /ios/apps/query` a filter or sort naming one answers `422`.

On apps, `downloads_12m_months`, `downloads_ytd_months` and `downloads_prev_year_months`
say how many months of estimates each downloads figure sums, so a `downloads_12m_months`
below 12 means the figure covers less than its window. `yearly_recalculated` is when the
yearly values were last recomputed, as an ISO 8601 date-time. Every one of these fields is
`null` when there is no data.

`POST /{store}/apps/query` and `POST /{store}/apps/similar` return them in their default
field list, sort by the six totals and filter on them as ranges. `GET /{store}/apps` and
`GET /{store}/apps/{id}` return them too. Developer records (`GET /{store}/developers`,
`GET /{store}/developers/{id}`, `POST /{store}/developers/query`) carry the totals and
`yearly_recalculated` but no month counts, and `POST /{store}/developers/query` sorts and
filters on the totals.

```bash
curl -s -X POST -H 'API-KEY: YOUR_KEY' -H 'Content-Type: application/json' \
  'https://api.appstorespy.com/v1/play/apps/query' \
  -d '{"sort": "-installs_12m", "limit": 2,
       "fields": ["id", "name", "installs_12m", "downloads_12m", "downloads_12m_months"],
       "filter": {"downloads_12m": {"gte": 1000000}}}'
```

## Listings in any language

`GET /{store}/apps/{id}` serves the languages AppstoreSpy stores. For the store listing in
any language, `GET /play/apps/{id}/listing?country=ID&language=id` returns the title, short
and full description, what's new, icon, feature graphic, trailer, screenshots, installs,
rating, version, developer, category, price and the other facts the store page shows. It
reads what AppstoreSpy holds and crawls Google Play when it holds nothing. `language` takes
any Google Play Console locale (`id`, `th`, `hi_IN`, `ur`, `fa`, `ms`, `pt_PT`, `es_ES`,
`uk`, …).

`translated` is `true` when Google Play is showing a machine translation because the
developer has not supplied that language; `translated_from` then names the source
language the way Google Play spells it in the requested language.

`freshness` says how old the listing may be:

| `freshness` | Answer |
|---|---|
| `any` (default) | the latest listing AppstoreSpy holds, whatever its age; a crawl only when it holds none |
| `1d`, `7d`, `30d` | an earlier crawl up to that age, else a new crawl |
| `live` | always a new crawl, or the one already running for this listing |

`crawled` says how old the data is, and `source` where it comes from: `crawl` (crawled while
the call waited), `kept` (an earlier crawl) or `database` (the app as AppstoreSpy last stored
it, where `translated` is `null`).

With `any`, an app removed from Google Play answers `200` with its last known listing:
`available` is `false` and `removed` says when AppstoreSpy detected it. Its texts can be in
another language than the one asked for; `language` names it. The other values answer `404`
for an app that is not on Google Play.

A call waits for a running crawl for up to about 30 seconds, then answers `202` with a
`crawl_id` and a `result_url`. `wait=false` returns the `202` at once. Wait the seconds its
`Retry-After` header names (10), then call `result_url`, the same path with `crawl_id`,
`country` and `language`. Repeat only while it answers `202`: a `200`, `404` or `502` is
final, and each repeated `200` or `404` costs a read:

```bash
curl -s -H 'API-KEY: YOUR_KEY' \
  'https://api.appstorespy.com/v1/play/apps/com.whatsapp/listing?country=US&language=en_US&crawl_id=CRAWL_ID'
```

A call with `crawl_id` never queues a crawl. Do not repeat a `freshness=live` call instead:
once the crawl ends, that queues and charges a new one. If a newer crawl of the same listing
replaced yours, the answer is the newer one's and its `crawl_id` says so. `502` means the
crawl failed: the call costs nothing, and the credit of the `202` that queued the crawl goes
back to the account that made that call. `crawl_id` and `freshness` together answer `400`.

A crawl costs 1 credit and reading the data 1 more:

| Call | Credits |
|---|---|
| Served from a kept listing or the database, a kept `404` included | 1 |
| Queued a crawl and answers with the listing or a `404` | 2 |
| Queued a crawl and answers `202` | 1 |
| Gets that crawl's result by `crawl_id`, a `404` included | 1 |
| `202` for a crawl another call queued | 0 |
| `400`, `422`, `429` and `5xx` | 0 |

The `X-Cost` response header carries what was charged. A call needs 2 credits in the balance
to start, a call with `crawl_id` 1; what it does not use is refunded.

`GET /play/apps/{id}/recrawl` is deprecated and stops working on 2027-04-15. Call the listing
with `freshness=live` instead: it returns the data and, in a language `GET /play/apps/{id}`
takes, also refreshes the app in AppstoreSpy.

### App Store listings

`GET /ios/apps/{id}/listing?country=DE&language=de_DE` is the App Store counterpart;
both listings are in the Pro and Business plans. It returns the name, subtitle, description,
promotional text, what's new, icon, trailer, screenshots by device (iPhone, iPad, Watch and
both iPhone Duo displays), ratings, version, dates, size, price, developer, category, age
rating, supported languages and links. `country` defaults to `US` and `language` to `en_US`.

`freshness`, `wait` and `crawl_id` work as described above, with the same defaults, the same
`202` answer and the same prices:

| Call | Credits |
|---|---|
| Served from a kept listing or the database, or gets a crawl's result by `crawl_id` | 1 |
| Queued a crawl and answers with its result | 2 |
| Queued a crawl and answers `202` | 1 |
| `202` for a crawl another call queued | 0 |

```bash
curl -s -H 'API-KEY: YOUR_KEY' \
  'https://api.appstorespy.com/v1/ios/apps/310633997/listing?country=US&language=en_US&freshness=live'
# X-Cost: 2
```

What differs from Google Play:

- `language` takes the 21 languages AppstoreSpy stores for the App Store, listed in the contract, not every locale, and there is no `translated` field. Vietnamese is `vi_VI` here, not the `vi` of `GET /ios/apps/{id}` and its recrawl, and there is no `es_419`: use `es_MX` or `es_ES`
- With `source` `database`, `currency` is `null`, `age_rating` is for the US only and `rating_count` can be `null`
- With `freshness=any`, an app that left the App Store or the storefront you asked for answers `200` with its last known listing and `available` `false`. The other values answer `404` for an app that is not in that storefront as an iPhone or iPad app
- A crawl in any language the call takes also refreshes the app in AppstoreSpy, its texts only in a language the app supports. `GET /ios/apps/{id}` shows it shortly after, not at once

`GET /ios/apps/{id}/recrawl` is deprecated and stops working on 2027-04-15. Call the listing
with `freshness=live` instead.

## iPhone Duo screenshots

App Store apps carry two more screenshot sets besides `screenshots`:
`screenshots_duo_inner` and `screenshots_duo_outer`, the screenshots for the inner and the
outer display of the iPhone Duo, as arrays of image URLs in the requested language. Each is
`null` when the app has none. They are App Store only; Google Play apps have no such field.

`GET /ios/apps/{id}` and `GET /ios/apps` return them. `POST /ios/apps/query` returns them
only when `fields` names them, since they are not in its default field list. Neither is a
filter. `GET /ios/apps/{id}/listing` returns them as `screenshots.DuoInner` and
`screenshots.DuoOuter`, empty lists when the app has none.

```bash
curl -s -H "API-KEY: $API_KEY" \
  "https://api.appstorespy.com/v1/ios/apps/1574776971?fields=name,screenshots_duo_inner,screenshots_duo_outer"
```

## Sorting and paging

`sort` takes a comma-separated list, with a leading `-` for descending:
`sort=-downloads_month,name`. Paging is `page` (1-based) and `limit`. List responses
carry the full result count in the `total-count` response header.

## Agents

The API is also an MCP server at `https://api.appstorespy.com/mcp`, exposing
read-only tools over both stores (listed by `tools/list`). Tool calls take the same
API key and cost the same credits as the endpoint each one wraps. See
[examples/mcp.json](examples/mcp.json).

- [MCP server](https://api.appstorespy.com/mcp): Streamable HTTP endpoint
- [Agentic access](https://api.appstorespy.com/agentic-access): what each operation costs and whether it reads, queues or writes
- [Agent skills](https://api.appstorespy.com/skills/): one SKILL.md per capability
- [llms.txt](https://api.appstorespy.com/llms.txt): an index of every agent document

## What is here

- [`examples/`](examples) — a curl walkthrough, a Python quickstart, an MCP client config
- [`postman/`](postman) — a collection covering all 40 operations, each with its price and unit, generated from the live contract
- [`spectral/`](spectral) — the ruleset the contract is linted against
- [`tools/`](tools) — regenerates the collection from the live contract: `python tools/generate_postman.py`

Every pull request runs `python tools/generate_postman.py --check`, which fails when the
committed collection differs from the generator's output, whether from a hand edit or
from a contract change; regenerate the collection to fix it.

## Support

[appstorespy.com/support](https://appstorespy.com/support) · support@appstorespy.com
