# NSE Paper Trading Platform

Educational paper trading API for NSE-listed equities. The platform uses virtual cash only and does not place real orders.

## Requirements

- Python 3.12
- PostgreSQL

## Local setup

1. Create a PostgreSQL database and a local `.env` file based on `.env.example`.
2. Create and activate a virtual environment, then install dependencies:

   ```bash
   python -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Apply migrations and start the API:

   ```bash
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

4. Open `/docs` for Swagger UI and `/health` for API/database readiness.

For a walkthrough of registration, authenticated requests, trades, alerts, and backtests, see [HOW_TO_USE.md](HOW_TO_USE.md).

## Trading flows

- Register with `POST /auth/register`, then exchange credentials for a JWT with `POST /auth/login`.
- Use a bearer token for account, trade, and portfolio routes.
- Submit `POST /trades` with `Idempotency-Key` (UUID). The server obtains the price and rejects stale quotes.
- Configure `SCHEDULER_ENABLED=true` to poll price alerts. Run a single application instance when the scheduler is enabled; multiple instances can make duplicate provider requests.
- With `DEMO_MODE=false`, BUY/SELL requests require weekday NSE regular hours, 09:15–15:30 Asia/Kolkata. Fresh quote validation still applies on all days. Demo mode bypasses the weekday/time gate.

## Deployment

`render.yaml` contains the Render web service definition. Set `DATABASE_URL` to the Neon PostgreSQL connection string and set `JWT_SECRET_KEY` to a randomly generated secret of at least 32 bytes in the Render dashboard. Render runs Alembic migrations at process start. Keep one instance while the in-process alert scheduler is enabled.

## CI and PostgreSQL tests

GitHub Actions uses Python 3.12 and a PostgreSQL 18 service. For local transaction tests, set `TEST_DATABASE_URL` to a migrated PostgreSQL database; otherwise those database integration tests are skipped.

## Checks

```bash
pytest
ruff check .
```

Market data comes through yfinance and is intended for simulation and education, not as a guaranteed real-time execution feed. Quote responses include the source bar timestamp and a stale flag.

Portfolio returns use the account's actual cash and holdings. The Nifty comparison is a passive price-return benchmark for initial cash from account creation, so it does not model the account's trading cash flows. A daily portfolio snapshot is captured on the first portfolio request for that local calendar date; dates without a request have no snapshot.

Never commit `.env` or production credentials. The initial cash value and charge rates must be reviewed before trading features are enabled.
