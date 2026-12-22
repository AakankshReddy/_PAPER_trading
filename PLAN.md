# PLAN.md — Paper Trading Platform

**Project:** NSE Paper Trading Platform  
**Duration:** 7 days  
**Target:** December 2026  
**Status:** In Progress
**Version:** MVP 1.0

---

# 1. Vision

Build a simulated stock trading platform for NSE-listed equities.

Every registered user receives ₹1,00,000 in virtual cash.

Users can practice trading, monitor portfolio performance, create price alerts and test trading strategies using historical market data.

The application uses simulated money only.

The initial interface is FastAPI Swagger UI.

The objective is to demonstrate strong backend engineering, database design, financial calculations, API development, testing and deployment.

---

# 2. Technology Stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 |
| Framework | FastAPI |
| Server | Uvicorn |
| Validation | Pydantic |
| Configuration | pydantic-settings |
| Database | PostgreSQL |
| ORM | SQLAlchemy 2.x |
| Migrations | Alembic |
| Driver | psycopg |
| Authentication | PyJWT |
| Password hashing | pwdlib + Argon2 |
| Market data | yfinance |
| Analytics | pandas |
| Scheduler | APScheduler |
| Testing | pytest + httpx |
| Linting | Ruff |
| Database hosting | Neon |
| Application hosting | Render |
| CI | GitHub Actions |

Python 3.12 is the target runtime. Do not silently switch Python versions.

---

# 3. Scope

## MVP features

1. User registration and login.
2. JWT authentication.
3. NSE stock price retrieval.
4. Historical stock data.
5. BUY and SELL operations.
6. Brokerage and tax calculations.
7. Portfolio holdings.
8. Profit and loss.
9. Historical returns.
10. Nifty 50 comparison.
11. Price alerts.
12. Leaderboard.
13. Moving-average crossover backtesting.
14. Automated testing.
15. Deployment.

## Out of scope

- Real-money trading.
- Broker integrations.
- Short selling.
- Margin trading.
- Derivatives.
- React frontend.
- Mobile application.
- Redis.
- WebSockets.
- Docker.
- Machine learning predictions.

---

# 4. Initial Project Structure

```text
paper-trading/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   │
│   ├── routers/
│   │   ├── auth.py
│   │   ├── stocks.py
│   │   ├── trades.py
│   │   ├── portfolio.py
│   │   ├── alerts.py
│   │   ├── leaderboard.py
│   │   └── backtest.py
│   │
│   └── services/
│       ├── auth.py
│       ├── prices.py
│       ├── trading.py
│       ├── charges.py
│       ├── returns.py
│       ├── alerts.py
│       └── backtest.py
│
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_stocks.py
│   ├── test_trading.py
│   ├── test_portfolio.py
│   ├── test_returns.py
│   ├── test_alerts.py
│   └── test_backtest.py
│
├── alembic/
│   └── versions/
│
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
├── AGENTS.md
└── PLAN.md
```

---

# 5. Database Design

Use PostgreSQL and SQLAlchemy.

## Users

```text
users
-----
id
display_name
email
password_hash
cash
created_at
```

Requirements:
- Unique email.
- Password hash only.
- Initial cash ₹1,00,000.
- NUMERIC monetary field.
- Cash is a projection reconciled against persisted trade history.

## Holdings

```text
holdings
--------
id
user_id
symbol
quantity
avg_price
updated_at
```

Requirements:
- Foreign key to users.
- UNIQUE(user_id, symbol).
- Quantity cannot be negative.
- Average purchase price must be non-negative.
- Holdings are projections reconciled against persisted trade history.

## Trades

```text
trades
------
id
user_id
symbol
side
quantity
price
charges
strategy_tag
created_at
```

Requirements:
- BUY or SELL side.
- Positive quantity.
- Positive execution price.
- Non-negative charges.
- Foreign key to users.

## Alerts

```text
alerts
------
id
user_id
symbol
condition
target_price
triggered_at
created_at
```

Requirements:
- ABOVE or BELOW condition.
- Positive target price.
- Ownership validation.
- One-time trigger behavior.

## Future database extensions

Consider:
- Portfolio snapshots.
- Orders.
- Watchlists.

Do not add these prematurely. Portfolio snapshots are required before claiming accurate historical portfolio performance.

---

# 6. API Design

## Authentication

```text
POST /auth/register
POST /auth/login
```

Register users and issue JWT access tokens.

## Stocks

```text
GET /stocks/{symbol}
GET /stocks/{symbol}/history
```

Return current available price and historical OHLCV data.

Include price timestamps.

## Trades

```text
POST /trades
GET /trades
```

Support:
- BUY.
- SELL.
- Quantity.
- Strategy tag.
- Pagination.
- Symbol filtering.
- Date filtering.

## Portfolio

```text
GET /portfolio
GET /portfolio/returns
```

Return cash, holdings, portfolio equity, P&L and benchmark comparison.

## Alerts

```text
POST /alerts
GET /alerts
DELETE /alerts/{id}
```

## Leaderboard

```text
GET /leaderboard
```

Rank users by portfolio percentage return.

Expose display names only.

## Backtesting

```text
POST /backtest
```

Accept:
- Symbol.
- Start date.
- End date.
- Short moving-average window.
- Long moving-average window.

Return strategy performance and benchmark comparison.

---

# 7. Financial Calculation Requirements

All monetary calculations use Decimal.

All monetary database fields use NUMERIC.

## Decisions confirmed

- Include buy charges in weighted-average cost basis. This makes the position's cost basis reflect the full cash spent to acquire it.
- Use the latest available yfinance quote as the execution price, provided its timestamp is within the configured maximum age. The server determines the price; clients do not submit execution prices. Reject a trade when a fresh quote is unavailable.
- Treat persisted trades as the authority for cash and position changes. Keep user cash and holdings as transactionally updated projections, and provide a reconciliation path to rebuild/check them from trade history.
- Apply the existing `MAX_PRICE_AGE_SECONDS` setting (default 120 seconds) to quote freshness. Obtain the quote before opening the trading transaction so no provider network call occurs while database rows are locked; recheck its timestamp inside the transaction.
- Prioritize the secure core flow (authentication, fresh stock prices, atomic trades, portfolio calculations, and PostgreSQL tests) if the seven-day schedule is constrained. Alerts, leaderboard, and backtesting are deferred in that order; financial correctness and essential tests are not cut.
- Represent NSE cash-equity quantities as positive whole shares and INR amounts to two decimal places. Reject excess precision at the API boundary. Use a documented Decimal rounding rule for computed charges and totals.
- Round monetary charge components and final INR totals to paise using `Decimal` with `ROUND_HALF_UP`. Keep charge rates configurable and verify them against authoritative published schedules before enabling trades; placeholder rates must never be treated as confirmed.
- For the initial delivery-equity simulation, use the published NSE cash-market transaction charge of ₹307 per crore per side (effective March 1, 2026), delivery STT of 0.10% on each side, SEBI turnover fee of ₹10 per crore, buyer stamp duty of 0.015%, and 18% GST on brokerage/exchange/SEBI service charges. Default brokerage is ₹0 because no broker tariff is represented; it can be configured per order. Recheck rates before release and after their effective dates.

Rate references: [NSE transaction-charge circular NSE/FA/73061](https://nsearchives.nseindia.com/content/circulars/FA73061.pdf) and [NSE levies guidance](https://betanseapi.nseindia.com/static/invest/first-time-investor-sebi-turnover-fees-stt-other-levies).

## BUY

```text
Gross value = quantity × execution price

Total cost = gross value + buy charges

New cash = old cash - total cost
```

## Average purchase price

```text
New average price =
(
    old quantity × old average price
    +
    new quantity × new execution price
    +
    buy charges
)
/
total quantity
```

Purchase charges are incorporated into the cost basis, consistently across accounting and returns.

## SELL

```text
Gross proceeds = quantity × execution price

Net proceeds = gross proceeds - sell charges

New cash = old cash + net proceeds
```

## Realized P&L

```text
Realized P&L =
sold quantity × (sale price - average cost)
- applicable sale charges
```

## Unrealized P&L

```text
Unrealized P&L =
current market value - remaining cost basis
```

## Portfolio equity

```text
Portfolio equity =
available cash + current market value of holdings
```

## Percentage return

```text
Return % =
((current equity - initial capital) / initial capital) × 100
```

Make sure the return methodology includes all relevant trading costs without double-counting them.

---

# 8. Seven-Day Development Roadmap

# DAY 1 — Foundation

**Goal:** Establish a working application and database.

### Tasks

- [ ] Create Git repository.
- [ ] Set up Python 3.12 environment.
- [ ] Initialize FastAPI.
- [ ] Install dependencies.
- [ ] Create configuration module.
- [ ] Configure environment variables.
- [ ] Set up PostgreSQL on Neon.
- [ ] Configure SQLAlchemy.
- [ ] Create initial models.
- [ ] Configure Alembic.
- [ ] Generate initial migration.
- [ ] Add health endpoint.
- [ ] Deploy initial API to Render.

### Acceptance criteria

- Application starts.
- PostgreSQL connection succeeds.
- Migrations run successfully.
- Swagger documentation loads.
- Deployment responds successfully.
- Secrets are not committed.

### Deliverable

Working FastAPI and PostgreSQL foundation.

---

# DAY 2 — Authentication and Market Data

**Goal:** Users can register, authenticate and retrieve stock information.

### Authentication tasks

- [ ] User registration.
- [ ] Duplicate email validation.
- [ ] Argon2 password hashing.
- [ ] Login.
- [ ] JWT creation.
- [ ] JWT verification.
- [ ] Authenticated-user dependency.
- [ ] Protected endpoints.

### Market-data tasks

- [ ] Integrate yfinance.
- [ ] Normalize NSE symbols.
- [ ] Retrieve latest available price.
- [ ] Retrieve historical prices.
- [ ] Add caching.
- [ ] Record timestamps.
- [ ] Handle provider failures.
- [ ] Reject stale execution prices.

### Acceptance criteria

- Registration works.
- Duplicate accounts are rejected.
- Passwords are hashed.
- Invalid tokens are rejected.
- Authenticated users can access protected endpoints.
- Valid symbols return price information.
- Invalid symbols are handled gracefully.

### Deliverable

Working authentication and stock endpoints.

---

# DAY 3 — Trading Engine

**Goal:** Implement correct BUY and SELL operations.

### Tasks

- [ ] Implement charge calculation service.
- [ ] Verify current charge rates.
- [ ] Implement BUY.
- [ ] Implement SELL.
- [ ] Validate cash.
- [ ] Validate holdings.
- [ ] Implement weighted-average cost.
- [ ] Implement realized P&L.
- [ ] Implement row-level locking.
- [ ] Implement atomic transactions.
- [ ] Record trade history.
- [ ] Implement market-hours validation.
- [ ] Implement DEMO_MODE.
- [ ] Write trading tests.

### Acceptance criteria

- BUY updates cash and holdings.
- SELL updates cash and holdings.
- Charges are deducted correctly.
- Insufficient cash is rejected.
- Insufficient holdings are rejected.
- Negative quantities are rejected.
- Invalid prices are rejected.
- Concurrent trades cannot overspend.
- Failed trades roll back completely.
- Trade history is persisted.

### Deliverable

Reliable simulated trading engine.

---

# DAY 4 — Portfolio and Returns

**Goal:** Calculate portfolio performance correctly.

### Tasks

- [ ] Portfolio summary endpoint.
- [ ] Available cash.
- [ ] Invested cost basis.
- [ ] Current market value.
- [ ] Realized P&L.
- [ ] Unrealized P&L.
- [ ] Total equity.
- [ ] Absolute return.
- [ ] Percentage return.
- [ ] Portfolio snapshots.
- [ ] Historical returns.
- [ ] Nifty 50 benchmark data.
- [ ] Benchmark comparison.
- [ ] Unit tests.

### Acceptance criteria

- Portfolio values match manual calculations.
- Realized and unrealized P&L are separated.
- Charges are accounted for consistently.
- Historical returns use actual snapshots.
- Benchmark dates are aligned.
- Missing market prices are handled explicitly.

### Deliverable

Functional portfolio and returns APIs.

---

# DAY 5 — Alerts and Leaderboard

**Goal:** Implement additional platform features.

### Alerts tasks

- [ ] Create alerts.
- [ ] List alerts.
- [ ] Delete alerts.
- [ ] Implement scheduled price checking.
- [ ] Implement ABOVE condition.
- [ ] Implement BELOW condition.
- [ ] Implement one-time triggering.
- [ ] Prevent duplicate triggers.
- [ ] Validate alert ownership.

### Leaderboard tasks

- [ ] Aggregate portfolio equity.
- [ ] Calculate user returns.
- [ ] Rank users.
- [ ] Return display names only.
- [ ] Protect private information.

### Acceptance criteria

- Alert conditions trigger correctly.
- Alerts trigger only once.
- Users cannot access other users' alerts.
- Leaderboard ranking is correct.
- Private user information remains hidden.

### Deliverable

Working alerts and leaderboard.

---

# DAY 6 — Backtesting

**Goal:** Implement a historical moving-average crossover strategy.

### Tasks

- [ ] Design independent backtesting service.
- [ ] Retrieve historical daily data.
- [ ] Implement short moving average.
- [ ] Implement long moving average.
- [ ] Generate BUY signals.
- [ ] Generate SELL signals.
- [ ] Execute signals on next trading day.
- [ ] Simulate positions.
- [ ] Simulate cash.
- [ ] Include charges.
- [ ] Calculate strategy returns.
- [ ] Calculate Nifty 50 benchmark returns.
- [ ] Calculate maximum drawdown.
- [ ] Generate equity curve.
- [ ] Implement backtesting endpoint.
- [ ] Write tests.

### Acceptance criteria

- Indicators calculate correctly.
- No look-ahead bias.
- Trades execute on subsequent trading days.
- Charges are included.
- Benchmark uses matching dates.
- Invalid inputs are rejected.
- Results are reproducible with fixed input data.

### Deliverable

Working backtesting API.

---

# DAY 7 — Testing, CI and Deployment

**Goal:** Finish a reliable and demonstrable MVP.

### Tasks

- [ ] Run complete test suite.
- [ ] Test trading concurrency against PostgreSQL.
- [ ] Verify authentication security.
- [ ] Test database rollback.
- [ ] Test financial calculations.
- [ ] Test backtesting.
- [ ] Run Ruff.
- [ ] Fix outstanding bugs.
- [ ] Configure GitHub Actions.
- [ ] Verify production environment variables.
- [ ] Create demo account.
- [ ] Complete README.
- [ ] Document architecture.
- [ ] Document API endpoints.
- [ ] Document limitations.
- [ ] Verify Swagger deployment.
- [ ] Tag MVP release.

### Acceptance criteria

- Critical tests pass.
- CI passes.
- No secrets are exposed.
- Deployment works.
- Demo account works.
- README is complete.
- Another developer can run the project using the instructions.

### Deliverable

Publicly deployed MVP.

---

# 9. Testing Strategy

Tests must be written throughout development, not postponed until Day 7.

## Unit testing

Test:
- Charges.
- Weighted-average cost.
- Realized P&L.
- Unrealized P&L.
- Returns.
- Moving-average calculations.
- Signal generation.
- Drawdown.
- Market-hours rules.

## Integration testing

Test:
- Registration and login.
- JWT authentication.
- Database persistence.
- BUY and SELL.
- Transaction rollback.
- Concurrent trade requests.
- Portfolio calculations.
- Alert triggering.
- Backtesting API.

## Edge cases

- Zero quantity.
- Negative quantity.
- Insufficient cash.
- Insufficient holdings.
- Invalid stock symbol.
- Missing price.
- Stale price.
- Invalid JWT.
- Duplicate email.
- Concurrent purchases.
- Database failure.
- Missing historical data.
- Market holiday.
- Empty portfolio.
- No trading signals.

Use mocked market-data responses for deterministic tests.

---

# 10. Environment Variables

Maintain .env.example.

```env
DATABASE_URL=

JWT_SECRET_KEY=
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

INITIAL_CASH=100000

DEMO_MODE=true

PRICE_CACHE_TTL_SECONDS=30
MAX_PRICE_AGE_SECONDS=120

BROKERAGE_RATE=
STT_RATE=
EXCHANGE_CHARGE_RATE=
GST_RATE=
SEBI_CHARGE_RATE=
STAMP_DUTY_RATE=

LOG_LEVEL=INFO
```

Use separate configuration where charge rates or rules differ by transaction side.

Never commit .env.

These charge values are placeholders and must be verified before use.

---

# 11. Deployment

## Neon

- Create PostgreSQL database.
- Configure connection string.
- Configure environment variables.
- Configure SQLAlchemy connection pool.
- Apply Alembic migrations.

## Render

- Connect GitHub repository.
- Configure build command.
- Configure start command.
- Add environment variables.
- Deploy FastAPI.
- Verify health endpoint.
- Verify Swagger UI.

Document free-tier limitations, sleeping services and scheduled-job reliability.

Do not assume an in-process scheduler is reliable across multiple application instances.

---

# 12. Risk Management

| Risk | Mitigation |
|---|---|
| yfinance failure | Caching and provider abstraction |
| Stale prices | Timestamp validation |
| Double spending | PostgreSQL row locking |
| Incorrect charges | Verified configurable rates |
| Backtest look-ahead bias | Next-day execution |
| Database failure | Atomic transactions |
| Hosting sleep | Document availability limitations |
| Duplicate scheduled jobs | Controlled scheduler deployment |
| Time constraints | Reduce optional features |

## If behind schedule

Cut features in this order:

1. Leaderboard.
2. Alerts.
3. Advanced historical performance reporting.

Never cut:
- Authentication.
- Trading correctness.
- Transaction safety.
- Charge calculations.
- Core portfolio calculations.
- Backtesting correctness.
- Essential tests.

---

# 13. Future Enhancements

After MVP:

### Infrastructure
- Docker.
- Docker Compose.
- Redis.
- Background workers.
- WebSockets.

### Trading
- Limit orders.
- Stop-loss orders.
- More strategies.
- Improved execution simulation.

### Analytics
- Sharpe ratio.
- Volatility.
- Drawdown analysis.
- Sector allocation.
- Advanced benchmarking.

### Frontend
- React dashboard.
- Portfolio charts.
- Trade history.
- Watchlists.
- Real-time updates.

These are not part of the initial seven-day scope.

---

# 14. Final Deliverables

- [ ] GitHub repository.
- [ ] Public API deployment.
- [ ] Swagger UI.
- [ ] Authentication.
- [ ] Stock market data.
- [ ] BUY and SELL operations.
- [ ] Transaction safety.
- [ ] Charge calculation.
- [ ] Portfolio management.
- [ ] Returns and Nifty comparison.
- [ ] Alerts.
- [ ] Leaderboard.
- [ ] Backtesting.
- [ ] Automated tests.
- [ ] GitHub Actions CI.
- [ ] Demo account.
- [ ] README.
- [ ] No committed secrets.

---

# 15. Progress Tracker

Update this section after every meaningful development session.

| Milestone | Status |
|---|---|
| Day 1 — Foundation | Implemented; deployment pending |
| Day 2 — Auth and market data | Implemented; provider verification pending |
| Day 3 — Trading engine | Implemented; PostgreSQL integration rerun pending |
| Day 4 — Portfolio and returns | Implemented; scheduled snapshot verification pending |
| Day 5 — Alerts and leaderboard | Implemented; scheduler verification pending |
| Day 6 — Backtesting | Implemented; authenticated route verification pending |
| Day 7 — Testing and deployment | In progress |

## Current milestone

Day 7 — Final testing and handoff.

## Current task

Run PostgreSQL integration tests and migration round-trip checks against a disposable PostgreSQL database. Then complete deployment and GitHub push after the required access and approval are available.

## Known issues

Python 3.12.16 and dependencies are installed in the ignored local `.venv`. Latest local verification: `pytest -q` passed (20 passed, 4 skipped); skips are PostgreSQL integration tests because `TEST_DATABASE_URL` is not configured and no local PostgreSQL server is listening. Ruff check and format checks passed. PostgreSQL migration round-trip and concurrency verification remain pending. The portfolio scheduler is enabled for the single Render instance and captures weekdays at 15:30 Asia/Kolkata. A stale/incomplete daily snapshot is replaced when a fresh valuation arrives later that day. Deployment has not been performed. GitHub push requires valid authentication and explicit approval.

## Next task

Configure a disposable PostgreSQL test database, run integration and migration downgrade/upgrade checks, then prepare deployment and request approval to push the verified commit.

---

# 16. Instructions for Codex

Treat this document as the project execution roadmap.

At the beginning of each new session:

1. Read AGENTS.md.
2. Read PLAN.md.
3. Inspect the actual repository.
4. Check Git status.
5. Determine which tasks are actually completed.
6. Identify the current milestone.
7. Recommend the next logical task.

During implementation:

- Follow milestone order.
- Work on one feature at a time.
- Verify acceptance criteria.
- Write tests alongside implementation.
- Do not mark unverified work complete.
- Record known issues.
- Document changes in technical decisions.

At the end of a meaningful session:

- Update progress.
- Record completed tasks.
- Record tests actually executed.
- Record test results.
- Record known issues.
- Identify the next task.

If actual implementation differs from this plan, explain why and update the plan.

Never assume a feature exists merely because it is listed here.
