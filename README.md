# Lead Finder

Find pharmaceutical sales leads across Algeria's wilayas, normalise contact
details, remove likely duplicates, apply a listing-completeness score, and export
Excel. Google Maps is the live source; Streamlit is the main interface.

## Try it without API keys

Use Python 3.11 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --locked --extra dev
uv run pytest
uv run python -m src.lead_finder.sample --out outputs/example
```

The offline example turns three fictional listings into two exported rows and
writes `sample.xlsx`, JSON, and a deduplication diagnostic. No provider calls.
[Example output](examples/sample-output.json) · [Dedup diagnostic](examples/dedup-report.json)

On 12 author-labelled synthetic pairs, the current matcher produces five true
merges, five true separations, one false merge, and one missed duplicate. These
are transparent regression cases, not measured real-world precision or recall.
Shared switchboards and large name variations remain known weaknesses.

## Search

```bash
cp .env.example .env
# Set APP_PASSWORD and GOOGLE_MAPS_API_KEY.
uv run streamlit run streamlit_app.py
```

Describe your business, select specialties/wilayas, then review the request
estimate before starting. DeepSeek questions are optional; defaults work without
its key. Lead scores describe listing completeness, not sales likelihood.

Searches save completed queries and leads to local SQLite. Keep the displayed
search ID and use **Open saved search** to resume. An interrupted in-flight query
may repeat, including its provider cost; completed queries are skipped.
Use a persistent filesystem for deployments. [Resume and cost details](docs/searches.md).

## Requests and cost

The application caps each query at three search pages and 60 detail lookups.
Preflight shows the remaining query count and a request upper bound. Cost stays
**unknown** unless you configure your current USD rates per 1,000 search/detail
requests. Rates are user inputs; no live price or billing guarantee is assumed.

The optional FastAPI interface runs locally:

```bash
uv run uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

`POST /api/search/estimate` previews a search; `POST /api/search/{id}/resume`
continues an incomplete search. API docs are at `/docs`.

## Layout

- `streamlit_app.py` — maintained wizard; `src/ui/app.py` forwards to it.
- `src/lead_finder/` — gathering, durable sessions, processing, export, offline sample.
- `src/api/` — optional local API.
- `tests/`, `fixtures/` — processing, provider-error, resume, and labelled-pair checks.
- `examples/`, `docs/` — fictional outputs and operating details.

Only practices with Maps listings are visible. Exact phone matching can merge
different people sharing a number; fuzzy matching can miss legitimate variants.
The quality rubric and data coverage need review before sales use.
