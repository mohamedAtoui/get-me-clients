# Lead Finder v1

Web-based tool (FastAPI + Streamlit) to help SMEs find potential clients.
V1 focuses on doctors in Algeria (all 58 wilayas) for pharmaceutical sales.

## Setup

```bash
# Install dependencies
uv sync

# Copy and configure environment
cp .env.example .env
# Add your API keys to .env

# Start FastAPI backend
uv run uvicorn src.api.main:app --reload

# In another terminal, start Streamlit frontend
uv run streamlit run src/ui/app.py
```

## Required API Keys

- **Google Maps API** - Get at https://console.cloud.google.com
- **DeepSeek API** - Get at https://platform.deepseek.com
