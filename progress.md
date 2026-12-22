# Paper Trading Platform Progress

**Updated:** 2026-12-23  
**Project:** NSE Paper Trading Platform  
**Current state:** The API runs locally. Core MVP features are implemented; final PostgreSQL verification, live provider checks, and deployment remain.

## Project decisions

- FastAPI + PostgreSQL with SQLAlchemy 2.x, Alembic, Pydantic Settings, PyJWT, Argon2 via pwdlib, yfinance, APScheduler, pytest, and Ruff.
- Indian NSE cash equities, long-only, whole-share quantities, virtual starting cash of ₹1,00,000.
- Money uses `Decimal`/PostgreSQL `NUMERIC`; INR rounding is to paise with `ROUND_HALF_UP`.
- Buy charges are included in weighted-average cost basis.
- Trade execution price is server-selected from a timestamped yfinance quote; stale quotes are rejected.
- Trade history is the authority for cash and holdings projections. A trade and its cash/holding updates are committed atomically, with user-row locking and idempotency keys.
- Default simulated brokerage is ₹0 because no particular broker tariff is represented. Exchange/regulatory rates are configurable and documented in `PLAN.md`.
- `DEMO_MODE=true` bypasses the weekday/time market gate for demonstrations, but does not bypass quote freshness. Render is configured with `DEMO_MODE=false`.

## Implemented work

### Foundation and identity

- FastAPI application with Swagger UI and database health check.
- Environment settings, SQLAlchemy engine/session, User model, Alembic configuration, and migrations.
- Registration, login, Argon2 password hashing, signed JWTs, current-user route, and auth dependencies.
- `.env.example`, `.gitignore`, Python target marker, and local setup README.

### Market data and trading

- yfinance quote and historical OHLCV services with NSE symbol normalization, `Decimal` conversion, timestamps, short-lived in-process quote cache, and stale-quote status.
- BUY/SELL transaction path with user/holding locks, cash/quantity checks, one-time idempotency, per-component charge records, and weighted-average cost including buy charges.
- PostgreSQL constraints and migrations for users, holdings, trades, snapshots, and alerts.
- Asia/Kolkata weekday session gate, with fresh-quote validation acting as a holiday/weekend guard. There is no standalone NSE holiday calendar.

### Portfolio, alerts, leaderboard, and backtesting

- Portfolio cash, holdings, equity, realized/unrealized P&L, and return endpoints.
- Daily portfolio snapshots at first request, plus weekday scheduled capture at 15:30 Asia/Kolkata for all users. A missing/stale snapshot can be updated when a later fresh valuation arrives on the same date.
- Nifty 50 passive price-return comparison from account creation. It assumes the initial capital was invested at the start date and does not model account cash flows.
- One-time ABOVE/BELOW alerts with ownership checks and APScheduler polling.
- Leaderboard ranks users with a fresh, complete saved valuation and returns display names only.
- Authenticated moving-average crossover backtest, adjusted Nifty benchmark, next-session-open fills, charges, equity curve, and maximum drawdown.
- GitHub Actions workflow, Render blueprint, and deployment notes.

## Verification

- Python 3.12.16 is installed under `/tmp`; project dependencies are installed in the ignored workspace `.venv/`.
- Latest non-PostgreSQL run: **20 passed, 4 skipped**. The skipped cases require `TEST_DATABASE_URL`.
- Latest Ruff check and format check: **passed**.
- FastAPI import check: **12 routes loaded**.
- Alembic migrations through `0004_alerts` were applied successfully to a temporary PostgreSQL 18 database.
- An earlier PostgreSQL integration run passed **23 tests**, including rollback, idempotency, and concurrent buys. After review fixes and addition of API route coverage, a newer full PostgreSQL run was interrupted. The route-test email input has since been fixed, but the complete latest PostgreSQL run remains unverified.
- Live yfinance calls and Render deployment have not been verified.

## Review follow-up

The user-provided review is in `CODE_REVIEW.MD`. Its main items have been addressed in source: market-hours/DEMO_MODE behavior, Nifty benchmark, JWT requirement for backtests, next-open fills, snapshot refresh and scheduled capture, specific trade error mapping, PostgreSQL test coverage, and roadmap status. The latest database test rerun remains the main verification gap.

## GitHub handoff

- The latest local commit is `6f06110 Complete review fixes and MVP delivery setup` on branch `main`; it includes the review fixes, CI workflow, Render blueprint, and PostgreSQL tests.
- The workspace currently has documentation/progress edits that are not committed. The latest commit's push status and GitHub authentication have not been verified in this session.
- Never paste a personal access token into chat. Configure GitHub authentication locally before pushing.

## Next steps

1. **Complete PostgreSQL verification:** set `TEST_DATABASE_URL` to a disposable test database, run the full suite including rollback, idempotency, concurrency and API route tests, then check migration downgrade/upgrade behavior.
2. **Re-run local checks:** run `pytest`, `ruff check .`, and `ruff format --check`; record the actual results and fix any failures.
3. **Verify market data:** exercise quote and history endpoints against yfinance, noting provider errors, stale quotes and non-real-time limitations.
4. **Review release assumptions:** recheck applicable charge rates against current authoritative schedules and decide whether to add a standalone NSE holiday calendar. The current session logic handles weekdays and hours but has no dedicated holiday calendar.
5. **Deploy and smoke-test:** configure Neon and Render environment variables, deploy, and verify `/health`, `/docs`, registration/login and key API flows. Keep the in-process scheduler to one instance.
6. **Publish the verified source:** configure GitHub authentication, commit the remaining workspace changes and push `main`. Do not put credentials in chat or source files.

See [HOW_TO_USE.md](HOW_TO_USE.md) for the local Swagger walkthrough.
