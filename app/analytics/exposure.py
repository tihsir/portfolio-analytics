"""
Exposure calculator for portfolio analytics.

Computes portfolio exposure by asset class and individual positions.
"""

from typing import Optional
from decimal import Decimal

from app.analytics.results import ExposureBreakdown, AssetExposure
from app.models import Portfolio, AssetClass


class ExposureCalculator:
    """
    Calculator for portfolio exposure analysis.
    
    Analyzes portfolio composition and computes:
    - Exposure by asset class (equity, fixed income, etc.)
    - Exposure by individual asset
    - Total market value
    - Implicit cash allocation
    
    Usage:
        calculator = ExposureCalculator()
        # With current prices for each asset
        prices = {"AAPL": 150.0, "MSFT": 380.0}
        result = calculator.compute(portfolio, prices)
    """
    
    def compute(
        self,
        portfolio: Portfolio,
        current_prices: dict[str, float],
    ) -> ExposureBreakdown:
        """
        Compute exposure breakdown for a portfolio.
        
        Args:
            portfolio: Portfolio ORM object with loaded positions
            current_prices: Map of asset ticker to current price
            
        Returns:
            ExposureBreakdown with asset class and position-level exposures
        """
        if not portfolio.portfolio_positions:
            return ExposureBreakdown()
        
        # Compute market values and aggregate by class
        by_asset_class: dict[str, float] = {}
        by_asset: list[AssetExposure] = []
        total_market_value = Decimal("0")
        total_weight = Decimal("0")
        
        for pp in portfolio.portfolio_positions:
            position = pp.position
            asset = position.asset
            weight = Decimal(str(pp.weight))
            
            # Get current price (use cost basis as fallback)
            price = current_prices.get(
                asset.ticker, 
                float(position.cost_basis)
            )
            
            # Compute market value for this position
            market_value = float(position.quantity) * price
            total_market_value += Decimal(str(market_value))
            total_weight += weight
            
            # Aggregate by asset class
            asset_class_name = asset.asset_class.value
            by_asset_class[asset_class_name] = (
                by_asset_class.get(asset_class_name, 0.0) + float(weight)
            )
            
            # Individual asset exposure
            by_asset.append(AssetExposure(
                name=asset.ticker,
                weight=float(weight),
                market_value=market_value,
            ))
        
        # Calculate implicit cash weight (if weights don't sum to 1)
        cash_weight = max(0.0, 1.0 - float(total_weight))
        
        # Sort by_asset by weight descending (largest positions first)
        by_asset.sort(key=lambda x: x.weight, reverse=True)
        
        return ExposureBreakdown(
            by_asset_class=by_asset_class,
            by_asset=by_asset,
            total_market_value=float(total_market_value),
            cash_weight=cash_weight,
        )
    
    def compute_from_weights(
        self,
        weights: dict[str, float],
        asset_classes: dict[str, AssetClass],
        market_values: Optional[dict[str, float]] = None,
    ) -> ExposureBreakdown:
        """
        Compute exposure from weight and asset class mappings.
        
        This is useful for scenario analysis where we don't have
        full Position objects.
        
        Args:
            weights: Map of asset ticker to weight
            asset_classes: Map of asset ticker to asset class
            market_values: Optional map of ticker to market value
            
        Returns:
            ExposureBreakdown
        """
        by_asset_class: dict[str, float] = {}
        by_asset: list[AssetExposure] = []
        total_market_value = 0.0
        total_weight = 0.0
        
        for ticker, weight in weights.items():
            total_weight += weight
            
            # Get asset class
            asset_class = asset_classes.get(ticker, AssetClass.EQUITY)
            class_name = asset_class.value
            by_asset_class[class_name] = by_asset_class.get(class_name, 0.0) + weight
            
            # Market value (if provided)
            mv = market_values.get(ticker, 0.0) if market_values else 0.0
            total_market_value += mv
            
            by_asset.append(AssetExposure(
                name=ticker,
                weight=weight,
                market_value=mv,
            ))
        
        by_asset.sort(key=lambda x: x.weight, reverse=True)
        cash_weight = max(0.0, 1.0 - total_weight)
        
        return ExposureBreakdown(
            by_asset_class=by_asset_class,
            by_asset=by_asset,
            total_market_value=total_market_value,
            cash_weight=cash_weight,
        )
