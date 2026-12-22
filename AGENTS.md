# AGENTS.md — Paper Trading Platform

## 1. Project Identity

Project: NSE Paper Trading Platform

Goal: Build a simulated stock trading REST API for Indian NSE equities.

Each registered user starts with ₹1,00,000 in virtual cash and can buy and sell stocks using simulated market prices.

This application:
- Does not execute real stock orders.
- Does not handle real money.
- Is intended for education and strategy experimentation.
- Must not present simulated performance as guaranteed investment returns.

Primary interface: FastAPI Swagger UI.

Read PLAN.md for the implementation roadmap and current progress.

---

## 2. Core Engineering Principles

Prioritize in this order:

1. Financial correctness.
2. Security.
3. Database integrity.
4. Correctness under concurrent requests.
5. Testability.
6. Maintainability.
7. Performance.
8. Development speed.

Do not sacrifice correctness to meet the one-week deadline.

Prefer simple, maintainable solutions over unnecessary abstractions.

Do not overengineer the MVP.

---

## 3. Technology Stack

Use these technologies:

| Purpose | Technology |
|---|---|
| Language | Python 3.12 |
| API | FastAPI |
| Server | Uvicorn |
| Validation | Pydantic |
| Configuration | pydantic-settings |
| Database | PostgreSQL |
| ORM | SQLAlchemy 2.x |
| Migrations | Alembic |
| PostgreSQL driver | psycopg |
| JWT | PyJWT |
| Password hashing | pwdlib + Argon2 |
| Market data | yfinance |
| Data analysis | pandas |
| Scheduled jobs | APScheduler |
| Testing | pytest + httpx |
| Linting | Ruff |
| Hosting | Render |
| Database hosting | Neon |
| CI | GitHub Actions |

Do not introduce additional infrastructure without a clear reason and approval.

Avoid Redis, Celery, Docker, React and WebSockets during the first MVP.

---

## 4. Architecture

Follow layered architecture.

Request flow:

Router → Service → Database → Response

### Routers

Responsible for:
- HTTP endpoints.
- Request handling.
- Authentication dependencies.
- Input validation.
- Response serialization.
- HTTP status codes.

Do not place business logic inside routers.

### Services

Responsible for:
- Business rules.
- Financial calculations.
- Trading operations.
- Portfolio calculations.
- Market-data integration.
- Backtesting.
- Alert processing.

### Database models

Responsible for:
- SQLAlchemy entities.
- Relationships.
- Database constraints.
- Indexes.

### Schemas

Responsible for:
- Request validation.
- Response validation.
- Public API structures.

Never expose password hashes or internal database information.

### Configuration

- Centralize environment settings.
- Read secrets from environment variables.
- Never hardcode credentials.
- Keep development and production settings separate.

Introduce a repository layer only when it improves the actual codebase.

---

## 5. Project Structure

Use this as the initial structure:

app/
    main.py
    config.py
    database.py
    models.py
    schemas.py

    routers/
        auth.py
        stocks.py
        trades.py
        portfolio.py
        alerts.py
        leaderboard.py
        backtest.py

    services/
        auth.py
        prices.py
        trading.py
        charges.py
        returns.py
        alerts.py
        backtest.py

tests/
    conftest.py
    test_auth.py
    test_stocks.py
    test_trading.py
    test_portfolio.py
    test_returns.py
    test_alerts.py
    test_backtest.py

alembic/
    versions/

.env.example
.gitignore
requirements.txt
README.md
AGENTS.md
PLAN.md

Modify the structure only when justified.

Do not create empty files or unnecessary directories prematurely.

---

## 6. Python Coding Standards

- Use Python 3.12.
- Use type hints.
- Follow PEP 8.
- Use descriptive names.
- Write small functions with clear responsibilities.
- Avoid duplicated logic.
- Avoid unnecessary classes.
- Avoid overly complicated abstractions.
- Use timezone-aware datetimes.
- Handle errors explicitly.
- Use docstrings for non-obvious functionality.
- Keep modules focused.

Use SQLAlchemy 2.x APIs rather than legacy query patterns.

Use Pydantic models for API validation.

Use Ruff for formatting and linting.

---

## 7. Critical Financial Rules

These rules are mandatory.

### Monetary precision

Never use Python float for monetary calculations.

Use:
- Decimal in Python.
- NUMERIC in PostgreSQL.

Define explicit precision and rounding rules.

Avoid converting financial values to binary floating-point representations.

### Trading constraints

The platform supports:
- Long-only trading.
- BUY and SELL operations.
- NSE-listed equities.

The platform does not support:
- Short selling.
- Margin.
- Derivatives.
- Real-money execution.

Reject:
- Zero or negative quantities.
- Invalid symbols.
- Invalid execution prices.
- Stale execution prices.
- Purchases with insufficient cash.
- Sales with insufficient holdings.

### Atomic trading

A trade must be completed entirely or not at all.

Within a single database transaction:

1. Lock the relevant user row using SELECT FOR UPDATE.
2. Validate the requested trade.
3. Validate execution price.
4. Calculate transaction charges.
5. Validate available cash or holdings.
6. Update user cash.
7. Update holdings.
8. Insert trade history.
9. Commit.

If anything fails, roll back the complete transaction.

Never update cash, holdings and trade history independently.

Do not assume SQLite provides PostgreSQL-equivalent row-locking behavior.

Use PostgreSQL for concurrency integration tests.

### Holdings

- Enforce UNIQUE(user_id, symbol).
- Prevent negative quantities.
- Maintain weighted-average purchase price.
- Handle fully sold positions correctly.
- Never allow holdings to become negative.

### Charges

Support configurable:
- Brokerage.
- STT.
- Exchange transaction charges.
- GST.
- SEBI charges.
- Stamp duty.

Do not invent or assume charge rates.

Verify the applicable rates against a current broker charges schedule.

Keep charge calculation separate from trading logic.

Document assumptions, applicable sides and rounding rules.

---

## 8. Market Data Rules

Use yfinance only behind the price service.

Never call yfinance directly from a router.

Requirements:

- Normalize NSE symbols consistently.
- Handle provider errors.
- Validate returned data.
- Cache recent responses.
- Record price timestamps.
- Reject stale execution prices.
- Handle missing historical data.
- Avoid silently using outdated prices.
- Keep the provider replaceable.

Do not assume that yfinance guarantees real-time NSE prices.

Clearly identify market-data limitations in the API and README.

---

## 9. Market Hours

Implement a dedicated market-hours service.

Requirements:

- Use Asia/Kolkata timezone.
- Account for regular NSE trading sessions.
- Account for weekends.
- Account for exchange holidays.
- Do not treat every weekday as a trading day.

Support an explicit DEMO_MODE configuration.

When DEMO_MODE is enabled, simulated trades may be performed outside regular market hours.

This setting must never enable real-money trading.

Keep holiday-calendar logic replaceable and document its data source.

---

## 10. Authentication and Security

Use:
- Argon2 password hashing.
- PyJWT.
- Configurable token expiration.

Requirements:

- Never store plaintext passwords.
- Never expose password hashes.
- Validate token signatures and expiration.
- Protect private endpoints.
- Check resource ownership.
- Prevent access to other users' records.
- Keep JWT secrets in environment variables.
- Never log passwords, JWTs or credentials.
- Never commit .env files.

Use secure error responses without exposing internal stack traces.

---

## 11. Portfolio Accounting

Keep these concepts separate:

- Available cash.
- Invested cost basis.
- Current market value.
- Realized P&L.
- Unrealized P&L.
- Total portfolio equity.
- Absolute return.
- Percentage return.

Use weighted-average cost basis for the MVP.

Portfolio equity:

Available cash + current market value of holdings.

Unrealized P&L:

Current market value - remaining cost basis.

Realized P&L:

Sale proceeds - corresponding cost basis - applicable sale charges.

Avoid double-counting charges.

Define how buy charges are reflected in the cost basis and how all charges affect portfolio returns.

Historical portfolio performance must use actual historical snapshots.

Do not reconstruct historical equity using today's holdings.

Compare portfolio performance with Nifty 50 using aligned dates.

---

## 12. Backtesting Rules

Backtesting must be independent of live trading execution.

Initial strategy: Moving-average crossover.

Requirements:

- Use historical daily data.
- Calculate indicators using past observations.
- Generate signals using completed candles.
- Execute at the next trading day's available price.
- Include transaction charges.
- Track simulated cash and positions.
- Calculate total returns.
- Calculate maximum drawdown.
- Compare against Nifty 50.
- Validate date ranges and strategy parameters.

Never use future information to generate current trading signals.

Handle missing observations and insufficient historical data explicitly.

Document limitations:
- Slippage.
- Liquidity.
- Data quality.
- Survivorship bias.
- Corporate actions.

---

## 13. Testing Rules

Every significant feature must include tests.

Prioritize:

### Authentication
- Registration.
- Duplicate email.
- Password hashing.
- Invalid credentials.
- Invalid JWT.
- Expired JWT.
- Authorization.

### Trading
- Successful BUY.
- Successful SELL.
- Insufficient cash.
- Insufficient holdings.
- Invalid quantities.
- Charges.
- Average cost.
- Database rollback.
- Concurrent trades.

### Portfolio
- Current market value.
- Realized P&L.
- Unrealized P&L.
- Total equity.
- Percentage return.
- Missing price data.

### Backtesting
- Moving-average calculation.
- Crossover detection.
- Next-day execution.
- Transaction charges.
- No look-ahead bias.
- Maximum drawdown.

Mock external market-data requests in unit tests.

Use a separate test database.

Never run destructive tests against production.

Test critical concurrency behavior against PostgreSQL.

---

## 14. Codex Operating Instructions

You are acting as a senior software engineering assistant.

### Before making changes

1. Read AGENTS.md.
2. Read relevant sections of PLAN.md.
3. Inspect the existing repository.
4. Check Git status.
5. Read relevant existing source files.
6. Understand the existing implementation.
7. Identify affected modules.
8. Explain the approach for significant changes.

Do not assume that planned functionality already exists.

### Implementation

- Work on one coherent feature at a time.
- Prefer small changes.
- Follow existing conventions.
- Preserve working functionality.
- Do not rewrite unrelated files.
- Do not introduce unnecessary dependencies.
- Do not change public API contracts without explaining why.
- Do not silently change financial assumptions.
- Do not implement future scope without approval.

### Verification

After implementation:

1. Inspect the Git diff.
2. Run relevant tests.
3. Run Ruff checks.
4. Fix failures caused by your changes.
5. Report any remaining failures.
6. Explain important design decisions.
7. Identify limitations.

Never claim tests passed without actually running them.

Never claim deployment succeeded without verification.

### Approval required

Ask before:
- Destructive database operations.
- Dropping or deleting production data.
- Significant dependency additions.
- Breaking schema changes.
- Changing authentication architecture.
- Changing financial charge assumptions.
- Deploying to production.
- Pushing commits to remote repositories.

Do not expose secrets when inspecting configuration files.

---

## 15. Developer Learning Rules

The project is also intended to develop the owner's backend engineering skills.

When implementing significant features:

- Explain why the implementation works.
- Explain important trade-offs.
- Identify common mistakes.
- Explain database behavior where relevant.
- Explain security implications.
- Distinguish necessary complexity from optional improvements.

Do not overwhelm the developer with explanations for trivial changes.

Do not hide important architectural decisions behind generated code.

Prefer teaching and implementation together.

---

## 16. Project Progress

PLAN.md is the source of truth for project milestones.

At the end of a meaningful task:

- Update completed tasks.
- Update the current milestone.
- Record tests and their actual results.
- Record known issues.
- Record architectural decisions.
- Specify the next task.

Never mark unverified work as completed.

Keep AGENTS.md stable unless project-wide engineering rules genuinely change.