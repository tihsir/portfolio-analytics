"""
Returns calculator for portfolio analytics.

Computes daily returns, cumulative returns, and annualized returns
from price time series data.
"""

from datetime import date
from typing import Optional
import numpy as np

from app.analytics.results import ReturnMetrics


class ReturnsCalculator:
    """
    Calculator for portfolio and asset returns.
    
    Computes returns from price time series using standard financial formulas.
    Supports both simple and log returns (defaults to simple returns).
    
    Usage:
        calculator = ReturnsCalculator()
        prices = [100.0, 102.0, 101.0, 105.0]
        dates = [date(2024,1,1), date(2024,1,2), date(2024,1,3), date(2024,1,4)]
        result = calculator.compute(prices, dates)
    """
    
    # Trading days per year (standard assumption)
    TRADING_DAYS_PER_YEAR = 252
    
    def __init__(self, use_log_returns: bool = False):
        """
        Initialize calculator.
        
        Args:
            use_log_returns: If True, compute log returns instead of simple returns.
                            Log returns are additive across time but less intuitive.
        """
        self.use_log_returns = use_log_returns
    
    def compute(
        self,
        prices: list[float],
        dates: Optional[list[date]] = None,
    ) -> ReturnMetrics:
        """
        Compute return metrics from price series.
        
        Args:
            prices: List of prices (chronologically ordered)
            dates: Optional list of dates corresponding to prices
            
        Returns:
            ReturnMetrics with daily returns, cumulative return, etc.
            
        Raises:
            ValueError: If prices list is empty or contains non-positive values
        """
        if not prices:
            return ReturnMetrics()
        
        if len(prices) < 2:
            # Need at least 2 prices to compute a return
            return ReturnMetrics(
                start_date=dates[0] if dates else None,
                end_date=dates[0] if dates else None,
            )
        
        # Convert to numpy for efficient computation
        prices_arr = np.array(prices, dtype=np.float64)
        
        # Validate prices
        if np.any(prices_arr <= 0):
            raise ValueError("Prices must be positive")
        
        # Compute daily returns
        daily_returns = self._compute_daily_returns(prices_arr)
        
        # Compute cumulative return
        cumulative_return = self._compute_cumulative_return(prices_arr)
        
        # Compute annualized return if we have enough data
        annualized_return = self._compute_annualized_return(
            cumulative_return, 
            len(prices)
        )
        
        return ReturnMetrics(
            daily_returns=daily_returns.tolist(),
            cumulative_return=float(cumulative_return),
            annualized_return=annualized_return,
            start_date=dates[0] if dates else None,
            end_date=dates[-1] if dates else None,
        )
    
    def _compute_daily_returns(self, prices: np.ndarray) -> np.ndarray:
        """
        Compute daily returns from prices.
        
        Simple return: (P_t - P_{t-1}) / P_{t-1}
        Log return: ln(P_t / P_{t-1})
        """
        if self.use_log_returns:
            return np.log(prices[1:] / prices[:-1])
        else:
            return (prices[1:] - prices[:-1]) / prices[:-1]
    
    def _compute_cumulative_return(self, prices: np.ndarray) -> float:
        """
        Compute total return over the period.
        
        Simple: (P_end - P_start) / P_start
        Log: ln(P_end / P_start)
        """
        if self.use_log_returns:
            return float(np.log(prices[-1] / prices[0]))
        else:
            return float((prices[-1] - prices[0]) / prices[0])
    
    def _compute_annualized_return(
        self, 
        cumulative_return: float, 
        num_periods: int
    ) -> Optional[float]:
        """
        Annualize the cumulative return.
        
        Uses compound annual growth rate (CAGR) formula:
        (1 + cumulative_return)^(252/n) - 1
        
        Returns None if less than ~1 month of data.
        """
        if num_periods < 21:  # Minimum ~1 month of trading days
            return None
        
        years = num_periods / self.TRADING_DAYS_PER_YEAR
        
        if self.use_log_returns:
            # Log returns can be directly scaled
            return cumulative_return / years
        else:
            # CAGR formula for simple returns
            if cumulative_return <= -1:
                # Total loss - can't annualize
                return None
            return float((1 + cumulative_return) ** (1 / years) - 1)
    
    def compute_weighted_returns(
        self,
        asset_returns: list[list[float]],
        weights: list[float],
    ) -> list[float]:
        """
        Compute portfolio returns from asset returns and weights.
        
        Args:
            asset_returns: List of return series for each asset
            weights: Portfolio weights for each asset
            
        Returns:
            Portfolio return series
            
        Note:
            All return series must have the same length.
        """
        if not asset_returns or not weights:
            return []
        
        # Convert to numpy arrays
        returns_matrix = np.array(asset_returns, dtype=np.float64)
        weights_arr = np.array(weights, dtype=np.float64)
        
        # Normalize weights if they don't sum to 1
        weight_sum = np.sum(weights_arr)
        if weight_sum > 0:
            weights_arr = weights_arr / weight_sum
        
        # Weighted sum: portfolio_return = sum(w_i * r_i)
        portfolio_returns = np.dot(weights_arr, returns_matrix)
        
        return portfolio_returns.tolist()
