"""
Analytics endpoints.

Compute and retrieve portfolio analytics.
"""

from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.services import AnalyticsService
from app.api.schemas import (
    PortfolioAnalyticsResponse,
    ReturnMetricsResponse,
    RiskMetricsResponse,
    ExposureResponse,
    ContributionResponse,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _format_analytics_response(analytics) -> PortfolioAnalyticsResponse:
    """Convert PortfolioAnalytics to API response format."""
    return PortfolioAnalyticsResponse(
        portfolio_id=analytics.portfolio_id,
        portfolio_name=analytics.portfolio_name,
        computed_at=analytics.computed_at,
        returns=ReturnMetricsResponse(
            cumulative_return=analytics.returns.cumulative_return,
            cumulative_return_pct=analytics.returns.cumulative_return_pct,
            annualized_return=analytics.returns.annualized_return,
            annualized_return_pct=analytics.returns.annualized_return_pct,
            start_date=analytics.returns.start_date,
            end_date=analytics.returns.end_date,
        ),
        risk=RiskMetricsResponse(
            volatility=analytics.risk.volatility,
            volatility_pct=analytics.risk.volatility_pct,
            sharpe_ratio=analytics.risk.sharpe_ratio,
            max_drawdown=analytics.risk.max_drawdown,
            max_drawdown_pct=analytics.risk.max_drawdown_pct,
            var_95=analytics.risk.var_95,
        ),
        exposure=ExposureResponse(
            by_asset_class=analytics.exposure.by_asset_class,
            by_asset=[
                {
                    "name": a.name,
                    "weight": a.weight,
                    "weight_pct": a.weight_pct,
                    "market_value": a.market_value,
                }
                for a in analytics.exposure.by_asset
            ],
            total_market_value=analytics.exposure.total_market_value,
            cash_weight=analytics.exposure.cash_weight,
        ),
        contribution=ContributionResponse(
            contributions=[
                {
                    "asset_ticker": c.asset_ticker,
                    "asset_name": c.asset_name,
                    "weight": c.weight,
                    "asset_return": c.asset_return,
                    "contribution": c.contribution,
                    "contribution_pct": c.contribution_pct,
                }
                for c in analytics.contribution.contributions
            ],
            total_return=analytics.contribution.total_return,
        ),
    )


@router.get("/portfolio/{portfolio_id}", response_model=PortfolioAnalyticsResponse)
def get_portfolio_analytics(
    portfolio_id: int,
    start_date: Optional[date] = Query(None, description="Analysis start date"),
    end_date: Optional[date] = Query(None, description="Analysis end date"),
    db: Session = Depends(get_db),
):
    """
    Compute analytics for a portfolio.
    
    Returns comprehensive analytics including:
    - Return metrics (cumulative, annualized)
    - Risk metrics (volatility, Sharpe ratio, max drawdown, VaR)
    - Exposure breakdown (by asset class and individual positions)
    - Performance contribution (attribution by asset)
    """
    service = AnalyticsService(db)
    analytics = service.get_portfolio_analytics(portfolio_id, start_date, end_date)
    
    if not analytics:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Portfolio {portfolio_id} not found",
        )
    
    return _format_analytics_response(analytics)


@router.get("/portfolio/{portfolio_id}/returns")
def get_portfolio_returns(
    portfolio_id: int,
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Get return metrics only for a portfolio.
    
    Lighter weight endpoint for just return data.
    """
    service = AnalyticsService(db)
    analytics = service.get_portfolio_analytics(portfolio_id, start_date, end_date)
    
    if not analytics:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Portfolio {portfolio_id} not found",
        )
    
    return {
        "portfolio_id": portfolio_id,
        "cumulative_return": analytics.returns.cumulative_return,
        "cumulative_return_pct": analytics.returns.cumulative_return_pct,
        "annualized_return": analytics.returns.annualized_return,
        "annualized_return_pct": analytics.returns.annualized_return_pct,
        "start_date": analytics.returns.start_date,
        "end_date": analytics.returns.end_date,
    }


@router.get("/portfolio/{portfolio_id}/risk")
def get_portfolio_risk(
    portfolio_id: int,
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Get risk metrics only for a portfolio.
    
    Lighter weight endpoint for just risk data.
    """
    service = AnalyticsService(db)
    analytics = service.get_portfolio_analytics(portfolio_id, start_date, end_date)
    
    if not analytics:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Portfolio {portfolio_id} not found",
        )
    
    return {
        "portfolio_id": portfolio_id,
        "volatility": analytics.risk.volatility,
        "volatility_pct": analytics.risk.volatility_pct,
        "sharpe_ratio": analytics.risk.sharpe_ratio,
        "max_drawdown": analytics.risk.max_drawdown,
        "max_drawdown_pct": analytics.risk.max_drawdown_pct,
        "var_95": analytics.risk.var_95,
    }


@router.get("/portfolio/{portfolio_id}/exposure")
def get_portfolio_exposure(
    portfolio_id: int,
    db: Session = Depends(get_db),
):
    """
    Get exposure breakdown for a portfolio.
    
    Shows allocation by asset class and individual positions.
    """
    service = AnalyticsService(db)
    analytics = service.get_portfolio_analytics(portfolio_id)
    
    if not analytics:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Portfolio {portfolio_id} not found",
        )
    
    return {
        "portfolio_id": portfolio_id,
        "by_asset_class": analytics.exposure.by_asset_class,
        "by_asset": [
            {
                "name": a.name,
                "weight": a.weight,
                "weight_pct": a.weight_pct,
                "market_value": a.market_value,
            }
            for a in analytics.exposure.by_asset
        ],
        "total_market_value": analytics.exposure.total_market_value,
        "cash_weight": analytics.exposure.cash_weight,
    }
