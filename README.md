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

## Checks

```bash
pytest
ruff check .
```

Market data comes through yfinance and is intended for simulation and education, not as a guaranteed real-time execution feed. Quote responses include the source bar timestamp and a stale flag.

Portfolio returns use the account's actual cash and holdings. The Nifty comparison is a passive price-return benchmark for initial cash from account creation, so it does not model the account's trading cash flows. A daily portfolio snapshot is captured on the first portfolio request for that local calendar date; dates without a request have no snapshot.

Never commit `.env` or production credentials. The initial cash value and charge rates must be reviewed before trading features are enabled.
