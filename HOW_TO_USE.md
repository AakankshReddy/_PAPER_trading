# How to Use the NSE Paper Trading API

This application simulates NSE equity trades with virtual money. It does not place real orders. Market quotes come from yfinance and may be delayed, unavailable, or stale.

## 1. Start the local application

From the project directory, activate the virtual environment and start Uvicorn:

```bash
cd /home/bale/paper_trading
source .venv/bin/activate
uvicorn app.main:app --reload
```

Keep this terminal open. Visit [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) for interactive API docs. Visit [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) to check API and database readiness. Press `Ctrl+C` in the terminal to stop the server.

## 2. Create an account and sign in

In Swagger, open **authentication → POST `/auth/register`**, click **Try it out**, and submit:

```json
{
  "display_name": "Your Name",
  "email": "you@example.com",
  "password": "choose-a-password"
}
```

Passwords must be at least 8 characters. Registration gives the account the configured starting virtual cash (₹1,00,000 by default).

Then open **POST `/auth/login`** and submit the same email and password. Copy `access_token` from the response. Click **Authorize** at the top of Swagger and enter the token (without adding `Bearer ` unless the dialog asks for it). Protected endpoints should then work for that account. Treat the token like a password; do not share it.

## 3. Try the read-only endpoints first

- **GET `/auth/me`** — see the signed-in account.
- **GET `/stocks/{symbol}`** — for example, enter `RELIANCE` to request a quote. Check `observed_at` and `stale` before relying on the quote.
- **GET `/stocks/{symbol}/history`** — retrieve daily price history. Supported periods include `1mo`, `3mo`, `6mo`, `1y`, `2y`, and `5y`.
- **GET `/portfolio`** — see cash, positions, equity, and P&L. With no holdings, the portfolio starts as cash.
- **GET `/portfolio/returns`** — see the current return and available snapshots. The Nifty comparison is a passive benchmark and does not model your trading cash flows.
- **GET `/leaderboard`** — view the public rankings.

Market-data endpoints depend on yfinance and internet access. A provider error is not necessarily an application or database failure.

## 4. Place a simulated trade

Only do this after you understand that it changes your account’s virtual cash and holdings. In Swagger, open **trades → POST `/trades`**. Example request body:

```json
{
  "symbol": "RELIANCE",
  "side": "BUY",
  "quantity": 1,
  "strategy_tag": "first practice trade"
}
```

The required `Idempotency-Key` header must be a UUID. Example:

```text
Idempotency-Key: 79db2783-16c1-46f4-8421-c80ab4419de1
```

Use a new UUID for each new trade. If retrying the same request after a timeout, reuse its original key to avoid creating a duplicate trade. The server selects the price from its market-data provider; you cannot set the execution price. The app rejects trades when the quote is stale, cash is insufficient, or holdings are insufficient. With `DEMO_MODE=true`, the regular weekday/time check is bypassed, but fresh quote validation still applies.

To sell, first own enough shares, then submit `side: "SELL"` with a positive whole-share quantity. Review **GET `/portfolio`** and **GET `/trades`** after the request.

## 5. Explore alerts and backtesting

- **POST `/alerts`** creates an authenticated one-time price alert. Example body: `{"symbol":"RELIANCE","condition":"ABOVE","target_price":"1500.00"}`. Use **GET `/alerts`** to list your alerts and **DELETE `/alerts/{alert_id}`** to remove one. Background alert polling requires `SCHEDULER_ENABLED=true` when starting the app.
- **POST `/backtest`** runs an authenticated moving-average crossover simulation. Set a date range no longer than five years and make `long_window` greater than `short_window`. For example: `{"symbol":"RELIANCE","start_date":"2024-01-01","end_date":"2025-01-01","short_window":20,"long_window":50}`. Backtesting uses historical provider data and is educational, not a prediction of future performance.

## If something goes wrong

- **401 Not authenticated:** sign in and use Swagger’s **Authorize** button.
- **503 on `/health`:** check that PostgreSQL is running and `DATABASE_URL` in `.env` is correct.
- **Quote unavailable or stale:** yfinance may have no recent bar or may be unavailable. Retry later; do not assume a stale quote is current.
- **Trade rejected:** read the response detail; check quote freshness, cash/holdings, market hours, and whether the idempotency key was reused for a different request.

Never paste `.env`, passwords, JWTs, or database credentials into chat or commit them to Git.
