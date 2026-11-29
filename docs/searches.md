# Durable searches and request estimates

`LEAD_FINDER_SESSION_DB` selects the local SQLite database (default
`data/searches.sqlite3`). Sessions persist criteria, raw leads, completed
`(wilaya, specialty)` pairs, progress, and final processed leads. API keys are not
stored. A file lock excludes concurrent execution of the same search across
processes. SQLite commits query results and completion together with full
synchronous writes.

Provider failures are terminal for that attempt and remain visible. A failed
text search or detail lookup never becomes a successful empty query. Legitimate
`ZERO_RESULTS` responses can be checkpointed complete. No automatic retries are
added. HTTP failure messages exclude URLs because provider URLs contain keys.

Resume reloads the durable record and skips completed queries. If the process
stops during a query, that query starts again; previously billed requests may
repeat. This is query-boundary recovery, not exactly-once provider billing.
A completed search returns its saved result without another provider call.
The same search cannot run concurrently, but different searches can.

Streamlit: save the displayed ID, reopen the app on the same persistent server,
and use **Open saved search**, then **Resume search**. The API offers
`POST /api/search/{id}/resume`, status, results, and download endpoints. Existing
in-memory searches from older versions cannot be recovered retrospectively.
Ephemeral hosting can erase the database on redeploy; mount persistent storage
when durability across deployments is required. The optional API has no separate
account/authentication layer; keep its default loopback binding.

## Preflight

Before provider requests, the UI/API show distinct query count and upper request
bounds from the enforced per-query page and result caps:

`remaining_queries × (max_pages_per_query + max_results_per_query)`

Defaults are three pages and 60 results. A detail request is made at most once
per retained result within that attempt. The estimate excludes prior attempts,
repeated interrupted queries, optional DeepSeek calls, credits, taxes, and any
external usage of the same account. It is not an account spending cap.

Optional environment settings, supplied from your current provider agreement:

- `GMAPS_SEARCH_PRICE_PER_1000`: USD per 1,000 search requests.
- `GMAPS_DETAILS_PRICE_PER_1000`: USD per 1,000 detail requests.

Both must be supplied for a dollar estimate. No provider prices are hardcoded or
looked up during a search. `POST /api/search/estimate` performs no provider call.

## Offline evidence

`fixtures/dedup-pairs.json` contains author-labelled, fictional pairs. The sample
command measures each pair after phone normalisation and exports every mistake.
It is deliberately small and keeps the shared-switchboard false merge and a
large-name-variation missed duplicate visible. It does not establish deployment
precision/recall. The sample listings are explicitly fictional, and `.invalid`
websites do not refer to real practices.

Excel export treats collected text as text rather than spreadsheet formulas.
The offline sample can be regenerated without keys or network access.
