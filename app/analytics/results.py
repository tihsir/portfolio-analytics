"""
Structured result types for analytics computations.

All analytics return these Pydantic models, ensuring:
- Type safety and validation
- Easy serialization to JSON for API responses
- Clear documentation of what each metric means
"""

from datetime import date
from typing import Optional
from pydantic import BaseModel, Field


class AnalyticsResult(BaseModel):
    """Base class for all analytics results."""
    
    computed_at: date = Field(
        default_factory=date.today,
        description="Date when analytics were computed"
    )


class ReturnMetrics(AnalyticsResult):
    """
    Portfolio return metrics.
    
    Contains both period returns and cumulative returns
    computed from price history.
    """
    
    daily_returns: list[float] = Field(
        default_factory=list,
        description="Daily returns as decimals (0.01 = 1%)"
    )
    cumulative_return: float = Field(
        default=0.0,
        description="Total return over the period as decimal"
    )
    annualized_return: Optional[float] = Field(
        default=None,
        description="Annualized return (requires > 1 year of data)"
    )
    start_date: Optional[date] = Field(
        default=None,
        description="Start of return calculation period"
    )
    end_date: Optional[date] = Field(
        default=None,
        description="End of return calculation period"
    )
    
    @property
    def cumulative_return_pct(self) -> float:
        """Cumulative return as percentage."""
        return self.cumulative_return * 100
    
    @property
    def annualized_return_pct(self) -> Optional[float]:
        """Annualized return as percentage."""
        if self.annualized_return is None:
            return None
        return self.annualized_return * 100


class RiskMetrics(AnalyticsResult):
    """
    Portfolio risk metrics.
    
    Volatility-based risk measures computed from return history.
    """
    
    volatility: float = Field(
        default=0.0,
        description="Annualized volatility (standard deviation of returns)"
    )
    daily_volatility: float = Field(
        default=0.0,
        description="Daily volatility (non-annualized)"
    )
    sharpe_ratio: Optional[float] = Field(
        default=None,
        description="Sharpe ratio (assumes 0% risk-free rate if not specified)"
    )
    max_drawdown: float = Field(
        default=0.0,
        description="Maximum peak-to-trough decline as decimal"
    )
    var_95: Optional[float] = Field(
        default=None,
        description="95% Value at Risk (daily)"
    )
    
    @property
    def volatility_pct(self) -> float:
        """Annualized volatility as percentage."""
        return self.volatility * 100
    
    @property
    def max_drawdown_pct(self) -> float:
        """Max drawdown as percentage."""
        return self.max_drawdown * 100


class AssetExposure(BaseModel):
    """Exposure to a single asset or asset class."""
    
    name: str = Field(description="Asset ticker or asset class name")
    weight: float = Field(description="Portfolio weight as decimal")
    market_value: float = Field(description="Market value in base currency")
    
    @property
    def weight_pct(self) -> float:
        """Weight as percentage."""
        return self.weight * 100


class ExposureBreakdown(AnalyticsResult):
    """
    Portfolio exposure analysis.
    
    Breaks down portfolio by asset class and individual positions.
    """
    
    by_asset_class: dict[str, float] = Field(
        default_factory=dict,
        description="Exposure by asset class (class -> weight)"
    )
    by_asset: list[AssetExposure] = Field(
        default_factory=list,
        description="Exposure by individual asset"
    )
    total_market_value: float = Field(
        default=0.0,
        description="Total portfolio market value"
    )
    cash_weight: float = Field(
        default=0.0,
        description="Implicit cash weight (1 - sum of position weights)"
    )


class AssetContribution(BaseModel):
    """Performance contribution from a single asset."""
    
    asset_ticker: str = Field(description="Asset ticker symbol")
    asset_name: str = Field(description="Asset full name")
    weight: float = Field(description="Portfolio weight")
    asset_return: float = Field(description="Asset's return over period")
    contribution: float = Field(description="Contribution to portfolio return")
    
    @property
    def contribution_pct(self) -> float:
        """Contribution as percentage points."""
        return self.contribution * 100


class PerformanceContribution(AnalyticsResult):
    """
    Performance attribution by asset.
    
    Shows how each position contributed to overall portfolio return.
    Contribution = weight * asset_return
    """
    
    contributions: list[AssetContribution] = Field(
        default_factory=list,
        description="Contribution from each asset"
    )
    total_return: float = Field(
        default=0.0,
        description="Total portfolio return (should equal sum of contributions)"
    )
    start_date: Optional[date] = Field(default=None)
    end_date: Optional[date] = Field(default=None)


class PortfolioAnalytics(AnalyticsResult):
    """
    Complete analytics package for a portfolio.
    
    Aggregates all analytics into a single response object.
    """
    
    portfolio_id: int = Field(description="Portfolio identifier")
    portfolio_name: str = Field(description="Portfolio name")
    returns: ReturnMetrics = Field(description="Return metrics")
    risk: RiskMetrics = Field(description="Risk metrics")
    exposure: ExposureBreakdown = Field(description="Exposure breakdown")
    contribution: PerformanceContribution = Field(description="Performance attribution")
