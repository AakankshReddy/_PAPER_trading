# Paper Trading Platform Progress

**Updated:** 2026-12-22  
**Project:** NSE Paper Trading Platform  
**Current state:** MVP source implementation is in progress; final PostgreSQL verification and GitHub push are pending.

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

- Remote: `https://github.com/AakankshReddy/PAPER_TRADING.git`
- Branch: `main`
- Local commit: `813926e Build NSE paper trading MVP foundation`
- The initial push failed because this environment has no usable GitHub HTTPS credential helper; its configured VS Code helper socket was unavailable. No SSH agent was available either.
- Later review fixes, CI/deployment files, and PostgreSQL test files remain uncommitted in the workspace. They are not on GitHub yet.
- Do not paste a personal access token into chat. Configure a GitHub credential helper or SSH agent in this environment, then commit the remaining changes and run `git push -u origin main`.

## Next steps

1. Rerun the complete suite with `TEST_DATABASE_URL` against the temporary PostgreSQL database, including rollback, concurrency, idempotency, and API route tests.
2. Fix any failures, then run pytest, `ruff check`, and `ruff format --check` again.
3. Review migration upgrade/downgrade behavior and confirm scheduler settings for one Render instance.
4. Commit the review follow-up and CI/deployment changes, then push `main` once GitHub authentication is configured.
5. Configure Neon/Render secrets and perform a deployment only after the user has supplied the hosting credentials.
