# Portfolio Analytics

Backend for portfolio management and analytics. Computes returns, risk metrics, exposure analysis, and supports scenario testing.

## Setup

```bash
pip install -r requirements.txt
uvicorn app.api.main:app --reload
```

API docs at http://localhost:8000/docs

## What it does

- Track portfolios with weighted positions
- Compute daily/cumulative returns, volatility, Sharpe ratio
- Break down exposure by asset class
- Run "what-if" scenarios (reweight, add/remove positions)

## Project structure

```
app/
├── api/          # FastAPI endpoints
├── analytics/    # Return/risk calculations
├── models/       # SQLAlchemy models
├── services/     # Business logic
└── db/           # Database config
tests/
├── unit/         # Analytics tests
└── integration/  # API tests
```

## API examples

```bash
# Generate sample data
curl -X POST http://localhost:8000/api/v1/data/generate \
  -H "Content-Type: application/json" \
  -d '{"start_date": "2024-01-01", "end_date": "2024-12-31"}'

# Get portfolio analytics
curl http://localhost:8000/api/v1/analytics/portfolio/1

# Run scenario
curl -X POST http://localhost:8000/api/v1/scenarios/portfolio/1/reweight \
  -H "Content-Type: application/json" \
  -d '{"new_weights": {"AAPL": 0.5, "MSFT": 0.3}}'
```

## Tests

```bash
pytest
pytest --cov=app  # with coverage
```

## Database

Uses SQLite by default. Set `DATABASE_URL` env var for PostgreSQL:

```
DATABASE_URL=postgresql://user:pass@localhost:5432/portfolio_db
```

## Notes

- Weights should sum to 1.0 for fully invested portfolios
- Returns use simple (not log) returns by default
- Volatility is annualized using sqrt(252)
- VaR uses historical simulation (95th percentile)
