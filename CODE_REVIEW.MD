Code Review - NSE Paper Trading Platform
Date: 2026-12-22
Verification
 * pytest: 18 passed. Run in a temporary virtual environment on Python 3.14; the project targets Python 3.12. The tests check calculations only and do not use a real database.
 * ruff check: exited with code 2 and printed nothing. The rerun was not approved, so lint status is unknown.
 * PostgreSQL migrations and concurrent-trade behaviour have not been tested.
What's working
 * Trade execution (app/services/trading.py): each trade runs in one transaction that locks the user row first (SELECT ... FOR UPDATE). Repeat requests with the same Idempotency-Key return the original trade. Money uses Decimal rounded to paise, and the weighted-average cost includes buy charges.
 * Database constraints (app/models.py): cash can't go negative, holdings must have a positive quantity, and each user has one holding per symbol (UNIQUE (user_id, symbol)).
 * Auth: passwords are hashed with Argon2. JWTs must carry sub (user ID), iat (issue time) and exp (expiry), and the secret must be at least 32 bytes.
 * Code structure: the router → service layering is kept, and yfinance is only called from app/services/prices.py.
Gaps and issues
 * No market-hours check and DEMO_MODE is unused. demo_mode is defined in app/config.py (default True) but nothing reads it. Trades are allowed at any time, weekends and holidays included. AGENTS.md requires an Asia/Kolkata market-hours service.
 * The backtest compares against the wrong benchmark. In app/services/backtest.py, benchmark_return_percent is the stock's own buy-and-hold return, not Nifty 50 as AGENTS.md requires.
 * The backtest endpoint needs no login. In app/routers/backtest.py, anyone can trigger up to five years of yfinance downloads per call, which invites abuse.
 * Portfolio snapshots are taken on the first portfolio request of each day. If prices are unavailable at that moment, the day stays recorded without a valuation. The leaderboard reads only the latest snapshot, so it is stale and leaves out users who haven't checked their portfolio recently.
 * Minor:
   * In app/services/portfolio.py, the docstring of _load_portfolio_data says it doesn't lock rows, but it uses with_for_update().
   * In app/routers/trades.py, the catch-all TradeRejectedError handler returns 404 "Account not found", so any new rejection type added later would get that wrong message.
   * Backtest trades fill at the next day's close; using the next day's open would be more realistic.
 * Missing tests: there are none for concurrent trades, rollback or portfolio endpoints against PostgreSQL, and none for the routes (the tests only cover the calculations).
 * PLAN.md is out of date: its progress table marks Days 5–6 "Not started", but alerts, leaderboard, backtesting and the scheduler are already built.
Suggested priority
 * Add the market-hours service and make it respect DEMO_MODE (issue 1).
 * Compare backtests against Nifty 50 (issue 2).
 * Require login for, or rate-limit, the backtest endpoint (issue 3).
 * Add tests against PostgreSQL for concurrent trades, rollback and the routes (issue 6).
 * Update the progress tracker in PLAN.md (issue 7).
Copilot sidebar excerpts
 *    * Missing tests: there are none for concurrent trades, rollback or portfolio endpoints against PostgreSQL and none for the routes (the tests only cover the calculations).
 *    * PLAN.md is out of date: its progress table marks Days 5-6 "Not started", but alerts, leaderboard, backtesting and the scheduler are already built.
 * User prompt: "Which of these should I fix first? Items 1 and 2 are the biggest gaps against AGENTS.md."
 * User prompt: "write the info in a file"
 * Copilot summary: "Edited CODE_REVIEW.md, 1 other step — I've saved the review to CODE_REVIEW.md in the project root. It also records the test results: 18 tests passed. Ruff's status is unknown, and the PostgreSQL migration and concurrency checks haven't been run. I added a suggested fix order at the end. 1 file changed +37 -0"

## Follow-up status — 2026-12-22

### Review items addressed

- Added an Asia/Kolkata NSE session check for weekdays from 09:15 to 15:30. `DEMO_MODE=true` bypasses the time gate, but trades still require a fresh quote. Render sets `DEMO_MODE=false`. There is no separate holiday calendar; quote freshness blocks stale holiday/weekend prices.
- Backtests compare adjusted Nifty 50 closes over the requested date range and now require JWT authentication.
- Backtest signals execute at the next session open using completed prior-session closes.
- APScheduler captures weekday portfolio snapshots at 15:30 Asia/Kolkata for all users. A stale/incomplete snapshot can be replaced by a later fresh valuation on the same date. The leaderboard ranks only users with a fresh complete snapshot.
- Fixed the portfolio loader docstring and replaced the broad trade rejection handler with specific error handling.
- Added PostgreSQL integration tests for rollback, idempotency, concurrent buys, and API routes.
- Updated the roadmap tracker; Days 5 and 6 are implemented, with verification still pending.

### Latest verification

- Python 3.12.16 and dependencies are installed in ignored `.venv/`.
- Latest local non-PostgreSQL run: 20 passed, 4 skipped. Skipped tests require `TEST_DATABASE_URL`.
- Latest Ruff check and format check passed.
- Migrations through `0004_alerts` were applied to a temporary PostgreSQL 18 database. An earlier PostgreSQL run passed 23 tests. The final rerun after adding the API route test was interrupted, so the latest route and review changes still need a complete PostgreSQL run.
- Live yfinance and Render deployment have not been verified.

### GitHub status

Commit `813926e` is local on branch `main`. GitHub rejected the push because this environment has no valid HTTPS credential helper or SSH agent. Configure GitHub authentication in this environment, then run `git push -u origin main`.
