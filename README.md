Pings Twelve Two sites on an interval so their free Render services stay awake.

`TARGET_URL` takes one URL or a comma-separated list. Each site is pinged on its own loop.

Render sleeps a free web service after about 15 minutes with no traffic. Keep `INTERVAL_MINUTES` under 14. The first request after sleep can take a minute or more, so `TIMEOUT_SECONDS` defaults to 120.

```bash
cp .env.example .env
docker compose up -d --build
docker compose logs -f
```

Tests:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
```
