# SocialPilot Backend

FastAPI backend for the SocialPilot Social Media Scheduler & Campaign Management Platform.

## Setup

```bash
cp .env.example .env
uv sync
```

## Run Development Server

```bash
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Run Tests

```bash
uv run pytest
```
