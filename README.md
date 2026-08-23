# Lead Finder

A lead-generation tool for pharmaceutical sales in Algeria. You describe what you
sell and who you sell to; it searches Google Maps across the 58 wilayas, cleans
and de-duplicates the results, scores each lead, and hands back an Excel file.

Built to replace manually trawling Google Maps for doctors' practices, one
province at a time.

![Step 2 of the wizard: choosing medical specialties and wilayas to search](docs/assets/wizard.png)

> **Results:** _(add what this was used for and how many leads it produced)_

## How it works

Four steps, in a Streamlit wizard:

1. **Describe the business** — what you sell, who your ideal client is.
2. **Narrow it down** — pick medical specialties and wilayas. DeepSeek writes the
   clarifying questions when a key is configured; otherwise a sensible default
   set is used.
3. **Search** — the Google Maps Places API is queried per specialty per wilaya
   (`"{specialty} doctor in {city}, Algeria"`), rate limited, with progress
   streamed back to the UI.
4. **Results** — metrics, a sortable table, and an `.xlsx` download.

**Lead scoring** is a weighted rubric in `processors/qualifier.py`: phone 25,
reviews 20, rating 20, website 15, complete address 10, specialty 10. ≥70 is
High, ≥40 Medium. Near-duplicate practices are collapsed with `rapidfuzz` before
scoring, since the same clinic often appears under several names.

## Run it

```bash
uv sync
cp .env.example .env        # fill in the keys below
uv run streamlit run streamlit_app.py
```

| Variable | Needed for |
|---|---|
| `APP_PASSWORD` | the login gate — **required**, the app is password-protected |
| `GOOGLE_MAPS_API_KEY` | the actual search — [console.cloud.google.com](https://console.cloud.google.com) |
| `DEEPSEEK_API_KEY` | AI-written clarifying questions; optional, falls back to defaults |

On Streamlit Community Cloud the entry point is `streamlit_app.py` and the same
three values go in **App settings → Secrets** (see `.streamlit/secrets.toml.example`).

There is also a FastAPI surface at `src/api/main.py` (`uv run uvicorn
src.api.main:app --reload`). It is an alternative front end — the Streamlit app
calls the orchestrator directly and does not depend on it.

## Layout

```
streamlit_app.py              the UI and the 4-step wizard
src/lead_finder/
  core/orchestrator.py        runs a search, streams progress
  gatherers/google_maps.py    the only live source: Places text search + details
  processors/                 normalise -> deduplicate (rapidfuzz) -> qualify
  exporters/excel.py          xlsxwriter output
  questions/                  DeepSeek question generation + default templates
  data/algeria_wilayas.py     all 58 wilayas
src/api/                      optional FastAPI surface
tests/                        normaliser, deduplicator, qualifier
```

## Limitations

- **Google Maps is the only source.** Practices with no Maps listing are invisible.
- **Rate limited to 50 requests/minute** by default; a full 58-wilaya sweep takes
  a while.
- Lead quality is a heuristic over listing completeness, not a signal about the
  practice itself.
