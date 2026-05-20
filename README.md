# ForecastIQ

A full-stack ML forecasting application — **Next.js 14 + FastAPI** — that runs 5 best-in-class time series models in parallel across multiple series simultaneously.

## Features

- 📂 **Data ingestion** — CSV/Excel upload, SQL (PostgreSQL, MySQL, SQLite), Cloud (Snowflake, BigQuery, Redshift)
- 🤖 **5 forecasting models** run in parallel per series:
  - Baseline (Naive / Seasonal Naive)
  - AutoARIMA (StatsForecast)
  - AutoETS / Holt-Winters (StatsForecast)
  - Prophet (Meta)
  - LightGBM (lag + rolling features, quantile CI)
- 📊 **Best-practice validation**: expanding window CV + walk-forward backtesting (user-selectable)
- 🏆 **Auto model selection** by lowest MAPE per series
- 🔀 **Ensemble forecast** — inverse-MAPE weighted blend
- 📈 **Metrics**: MAE, RMSE, MAPE
- 🔬 **Diagnostics**: ADF stationarity test, Ljung-Box residual test, LightGBM feature importance
- 📉 **Confidence intervals** on all model outputs
- 💾 **CSV export** of forecast results
- 🐳 **Dockerized** — one-command startup

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14 (App Router), Tailwind CSS, Recharts, TanStack Table |
| Backend | FastAPI, Python 3.11, structlog, pydantic-settings |
| ML | statsforecast, prophet, lightgbm, statsmodels, scikit-learn |
| Job Store | SQLite (SQLAlchemy) |
| Testing | pytest + jest (75 tests) |
| DevOps | Docker, docker-compose, Makefile |

## Quickstart

### Local development

```bash
# Install all dependencies
make install

# Start backend (:8000) + frontend (:3000)
make dev
```

### Docker

```bash
make build
make up
```

### Environment variables

Copy `backend/.env.example` to `backend/.env` and configure as needed.

## Testing

```bash
make test             # all tests
make test-coverage    # with HTML coverage report
```

## Phased Roadmap

- ✅ **MVP** — CSV upload, Baseline + ARIMA, core UI, Docker
- ✅ **Phase 1** — All 5 models, parallel execution, CV strategies, CI bands, multi-series UI
- 🔲 **Phase 2** — SQL/cloud DB connectors, ensembling UI, dark mode, structured logging
- 🔲 **Phase 3** — Property-based tests, CI/CD (GitHub Actions), coverage gate, README diagrams
