"""
Scenario analysis endpoints.

Run what-if scenarios on portfolios.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.services import AnalyticsService
from app.api.schemas import (
    ReweightScenarioRequest,
    AddPositionScenarioRequest,
    RemovePositionScenarioRequest,
    ScenarioResultResponse,
    ScenarioComparisonResponse,
    PortfolioAnalyticsResponse,
    ReturnMetricsResponse,
    RiskMetricsResponse,
    ExposureResponse,
    ContributionResponse,
)

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


def _format_analytics(analytics) -> PortfolioAnalyticsResponse:
    """Convert analytics to response format."""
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


def _format_scenario_result(result) -> ScenarioResultResponse:
    """Convert scenario result to response format."""
    return ScenarioResultResponse(
        scenario_name=result.scenario_name,
        scenario_type=result.scenario_type,
        computed_at=result.computed_at,
        baseline=_format_analytics(result.baseline),
        scenario=_format_analytics(result.scenario),
        comparison=ScenarioComparisonResponse(
            return_difference=result.return_difference,
            return_difference_pct=result.return_difference * 100,
            volatility_difference=result.volatility_difference,
            volatility_difference_pct=result.volatility_difference * 100,
            sharpe_difference=result.sharpe_difference,
            is_return_improved=result.is_return_improved,
            is_risk_reduced=result.is_risk_reduced,
        ),
    )


@router.post("/portfolio/{portfolio_id}/reweight", response_model=ScenarioResultResponse)
def run_reweight_scenario(
    portfolio_id: int,
    data: ReweightScenarioRequest,
    db: Session = Depends(get_db),
):
    """
    Run a reweighting scenario.
    
    Analyze the impact of changing position weights in the portfolio.
    Compares baseline analytics to the scenario analytics.
    
    Example:
        {"new_weights": {"AAPL": 0.3, "MSFT": 0.2}, "normalize": true}
    """
    service = AnalyticsService(db)
    
    try:
        result = service.run_reweight_scenario(
            portfolio_id=portfolio_id,
            new_weights=data.new_weights,
            normalize=data.normalize,
            start_date=data.start_date,
            end_date=data.end_date,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Portfolio {portfolio_id} not found",
        )
    
    return _format_scenario_result(result)


@router.post("/portfolio/{portfolio_id}/add-position", response_model=ScenarioResultResponse)
def run_add_position_scenario(
    portfolio_id: int,
    data: AddPositionScenarioRequest,
    db: Session = Depends(get_db),
):
    """
    Run an add position scenario.
    
    Analyze the impact of adding new positions to the portfolio.
    Existing positions can be scaled down to make room.
    
    Example:
        {"positions": {"GOOG": 0.1, "AMZN": 0.1}, "scale_existing": true}
    """
    service = AnalyticsService(db)
    
    try:
        result = service.run_add_position_scenario(
            portfolio_id=portfolio_id,
            new_positions=data.positions,
            scale_existing=data.scale_existing,
            start_date=data.start_date,
            end_date=data.end_date,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Portfolio {portfolio_id} not found",
        )
    
    return _format_scenario_result(result)


@router.post("/portfolio/{portfolio_id}/remove-position", response_model=ScenarioResultResponse)
def run_remove_position_scenario(
    portfolio_id: int,
    data: RemovePositionScenarioRequest,
    db: Session = Depends(get_db),
):
    """
    Run a remove position scenario.
    
    Analyze the impact of removing positions from the portfolio.
    Weight can be redistributed to remaining positions.
    
    Example:
        {"tickers": ["AAPL", "TSLA"], "redistribute": true}
    """
    service = AnalyticsService(db)
    
    try:
        result = service.run_remove_position_scenario(
            portfolio_id=portfolio_id,
            tickers=data.tickers,
            redistribute=data.redistribute,
            start_date=data.start_date,
            end_date=data.end_date,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Portfolio {portfolio_id} not found",
        )
    
    return _format_scenario_result(result)
