"""
Performance contribution calculator.

Computes how each position contributes to overall portfolio performance.
This is a key tool for performance attribution analysis.
"""

from datetime import date
from typing import Optional

from app.analytics.results import PerformanceContribution, AssetContribution


class ContributionCalculator:
    """
    Calculator for performance attribution.
    
    Computes contribution to return for each asset in the portfolio.
    Contribution = Weight * Asset Return
    
    Sum of all contributions equals total portfolio return.
    
    Usage:
        calculator = ContributionCalculator()
        positions = [
            {"ticker": "AAPL", "name": "Apple", "weight": 0.4, "return": 0.10},
            {"ticker": "MSFT", "name": "Microsoft", "weight": 0.6, "return": 0.05},
        ]
        result = calculator.compute(positions)
        # Total return: 0.4*0.10 + 0.6*0.05 = 0.07 (7%)
    """
    
    def compute(
        self,
        positions: list[dict],
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> PerformanceContribution:
        """
        Compute performance contribution from position data.
        
        Args:
            positions: List of dicts with keys:
                - ticker: Asset ticker
                - name: Asset name
                - weight: Portfolio weight
                - return: Asset return over period
            start_date: Period start date
            end_date: Period end date
            
        Returns:
            PerformanceContribution with attribution breakdown
        """
        if not positions:
            return PerformanceContribution()
        
        contributions: list[AssetContribution] = []
        total_return = 0.0
        
        for pos in positions:
            ticker = pos.get("ticker", "")
            name = pos.get("name", ticker)
            weight = float(pos.get("weight", 0))
            asset_return = float(pos.get("return", 0))
            
            # Contribution = weight * return
            contribution = weight * asset_return
            total_return += contribution
            
            contributions.append(AssetContribution(
                asset_ticker=ticker,
                asset_name=name,
                weight=weight,
                asset_return=asset_return,
                contribution=contribution,
            ))
        
        # Sort by contribution (largest positive first)
        contributions.sort(key=lambda x: x.contribution, reverse=True)
        
        return PerformanceContribution(
            contributions=contributions,
            total_return=total_return,
            start_date=start_date,
            end_date=end_date,
        )
    
    def compute_from_returns(
        self,
        asset_returns: dict[str, float],
        weights: dict[str, float],
        asset_names: Optional[dict[str, str]] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> PerformanceContribution:
        """
        Compute contribution from separate return and weight mappings.
        
        Args:
            asset_returns: Map of ticker to return
            weights: Map of ticker to weight
            asset_names: Optional map of ticker to full name
            start_date: Period start date
            end_date: Period end date
            
        Returns:
            PerformanceContribution
        """
        asset_names = asset_names or {}
        
        positions = []
        for ticker in weights:
            positions.append({
                "ticker": ticker,
                "name": asset_names.get(ticker, ticker),
                "weight": weights[ticker],
                "return": asset_returns.get(ticker, 0.0),
            })
        
        return self.compute(positions, start_date, end_date)
