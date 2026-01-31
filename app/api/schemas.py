"""
Pydantic schemas for API request/response validation.

Separates API schemas from database models to maintain clean boundaries.
"""

from datetime import date
from typing import Optional
from pydantic import BaseModel, Field

from app.models.asset import AssetClass


# ============================================================================
# Asset Schemas
# ============================================================================

class AssetCreate(BaseModel):
    """Request body for creating an asset."""
    ticker: str = Field(..., min_length=1, max_length=20, description="Trading symbol")
    name: str = Field(..., min_length=1, max_length=255, description="Asset name")
    asset_class: AssetClass = Field(default=AssetClass.EQUITY, description="Asset classification")


class AssetResponse(BaseModel):
    """Response for a single asset."""
    id: int
    ticker: str
    name: str
    asset_class: AssetClass
    
    model_config = {"from_attributes": True}


# ============================================================================
# Portfolio Schemas
# ============================================================================

class PortfolioCreate(BaseModel):
    """Request body for creating a portfolio."""
    name: str = Field(..., min_length=1, max_length=255, description="Portfolio name")
    description: Optional[str] = Field(None, description="Optional description")


class PositionAdd(BaseModel):
    """Request body for adding a position to a portfolio."""
    asset_id: int = Field(..., description="Asset ID")
    quantity: float = Field(..., gt=0, description="Number of units")
    cost_basis: float = Field(..., gt=0, description="Average cost per unit")
    weight: float = Field(..., ge=0, le=1, description="Portfolio weight (0-1)")


class PositionUpdate(BaseModel):
    """Request body for updating a position's weight."""
    weight: float = Field(..., ge=0, le=1, description="New portfolio weight (0-1)")


class PositionResponse(BaseModel):
    """Response for a position in a portfolio."""
    asset_ticker: str
    asset_name: str
    asset_class: AssetClass
    quantity: float
    cost_basis: float
    weight: float
    weight_pct: float = Field(description="Weight as percentage")


class PortfolioResponse(BaseModel):
    """Response for a portfolio (summary)."""
    id: int
    name: str
    description: Optional[str]
    
    model_config = {"from_attributes": True}


class PortfolioDetailResponse(BaseModel):
    """Response for a portfolio with positions."""
    id: int
    name: str
    description: Optional[str]
    positions: list[PositionResponse]
    total_weight: float


# ============================================================================
# Analytics Schemas
# ============================================================================

class AnalyticsRequest(BaseModel):
    """Request parameters for analytics computation."""
    start_date: Optional[date] = Field(None, description="Analysis start date")
    end_date: Optional[date] = Field(None, description="Analysis end date")


class ReturnMetricsResponse(BaseModel):
    """Return metrics in API response."""
    cumulative_return: float
    cumulative_return_pct: float
    annualized_return: Optional[float]
    annualized_return_pct: Optional[float]
    start_date: Optional[date]
    end_date: Optional[date]


class RiskMetricsResponse(BaseModel):
    """Risk metrics in API response."""
    volatility: float
    volatility_pct: float
    sharpe_ratio: Optional[float]
    max_drawdown: float
    max_drawdown_pct: float
    var_95: Optional[float]


class ExposureResponse(BaseModel):
    """Exposure breakdown in API response."""
    by_asset_class: dict[str, float]
    by_asset: list[dict]
    total_market_value: float
    cash_weight: float


class ContributionResponse(BaseModel):
    """Performance contribution in API response."""
    contributions: list[dict]
    total_return: float


class PortfolioAnalyticsResponse(BaseModel):
    """Complete analytics response."""
    portfolio_id: int
    portfolio_name: str
    computed_at: date
    returns: ReturnMetricsResponse
    risk: RiskMetricsResponse
    exposure: ExposureResponse
    contribution: ContributionResponse


# ============================================================================
# Scenario Schemas
# ============================================================================

class ReweightScenarioRequest(BaseModel):
    """Request for reweight scenario."""
    new_weights: dict[str, float] = Field(
        ..., 
        description="New weights by ticker"
    )
    normalize: bool = Field(
        default=True,
        description="Normalize weights to sum to 1"
    )
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class AddPositionScenarioRequest(BaseModel):
    """Request for add position scenario."""
    positions: dict[str, float] = Field(
        ...,
        description="Positions to add (ticker -> weight)"
    )
    scale_existing: bool = Field(
        default=True,
        description="Scale down existing positions"
    )
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class RemovePositionScenarioRequest(BaseModel):
    """Request for remove position scenario."""
    tickers: list[str] = Field(
        ...,
        description="Tickers to remove"
    )
    redistribute: bool = Field(
        default=True,
        description="Redistribute weight to remaining"
    )
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class ScenarioComparisonResponse(BaseModel):
    """Comparison between baseline and scenario."""
    return_difference: float
    return_difference_pct: float
    volatility_difference: float
    volatility_difference_pct: float
    sharpe_difference: Optional[float]
    is_return_improved: bool
    is_risk_reduced: bool


class ScenarioResultResponse(BaseModel):
    """Complete scenario analysis response."""
    scenario_name: str
    scenario_type: str
    computed_at: date
    baseline: PortfolioAnalyticsResponse
    scenario: PortfolioAnalyticsResponse
    comparison: ScenarioComparisonResponse


# ============================================================================
# Data Generation Schemas
# ============================================================================

class GenerateDataRequest(BaseModel):
    """Request for generating sample data."""
    start_date: date = Field(..., description="Price history start date")
    end_date: date = Field(..., description="Price history end date")


class GenerateDataResponse(BaseModel):
    """Response after generating sample data."""
    assets_created: int
    portfolios_created: int
    message: str
