"""
FastAPI application entry point.

Configures the application, includes routers, and sets up middleware.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.api.routes import (
    portfolios_router,
    assets_router,
    analytics_router,
    scenarios_router,
    data_router,
)

settings = get_settings()

# Create FastAPI application
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="""
## Portfolio Analytics Engine API

A production-grade backend for portfolio management, analytics computation,
and scenario analysis.

### Features

- **Portfolio Management**: Create and manage portfolios with positions
- **Asset Management**: Track assets and their price history
- **Analytics**: Compute returns, risk metrics, and performance attribution
- **Scenario Analysis**: Run what-if scenarios to evaluate allocation changes

### Quick Start

1. Generate sample data using `POST /api/v1/data/generate`
2. List portfolios with `GET /api/v1/portfolios`
3. Get analytics with `GET /api/v1/analytics/portfolio/{id}`
4. Run scenarios with `POST /api/v1/scenarios/portfolio/{id}/reweight`
    """,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health", tags=["health"])
def health_check():
    """
    Health check endpoint.
    
    Returns OK if the service is running.
    """
    return {"status": "ok", "version": settings.api_version}


# Include routers with /api/v1 prefix
API_PREFIX = "/api/v1"

app.include_router(portfolios_router, prefix=API_PREFIX)
app.include_router(assets_router, prefix=API_PREFIX)
app.include_router(analytics_router, prefix=API_PREFIX)
app.include_router(scenarios_router, prefix=API_PREFIX)
app.include_router(data_router, prefix=API_PREFIX)


# Database initialization hook (for development)
@app.on_event("startup")
async def startup_event():
    """
    Application startup hook.
    
    In development mode, creates database tables if they don't exist.
    For production, use Alembic migrations instead.
    """
    if settings.is_development:
        from app.db import engine, Base
        from app.models import Asset, Portfolio, Position, PortfolioPosition, TimeSeriesPrice
        
        # Create tables (development only)
        Base.metadata.create_all(bind=engine)
