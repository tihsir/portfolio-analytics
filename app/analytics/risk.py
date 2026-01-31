"""
Risk calculator for portfolio analytics.

Computes volatility, Sharpe ratio, Value at Risk, and drawdown metrics.
"""

from typing import Optional
import numpy as np

from app.analytics.results import RiskMetrics


class RiskCalculator:
    """
    Calculator for portfolio risk metrics.
    
    Computes standard risk measures from return series:
    - Volatility (standard deviation of returns, annualized)
    - Sharpe ratio (risk-adjusted return)
    - Maximum drawdown (worst peak-to-trough decline)
    - Value at Risk (quantile-based risk measure)
    
    Usage:
        calculator = RiskCalculator()
        daily_returns = [0.01, -0.02, 0.015, -0.005, 0.02]
        result = calculator.compute(daily_returns)
    """
    
    # Trading days per year
    TRADING_DAYS_PER_YEAR = 252
    
    def __init__(self, risk_free_rate: float = 0.0):
        """
        Initialize calculator.
        
        Args:
            risk_free_rate: Annual risk-free rate for Sharpe ratio calculation.
                           Default 0.0 (simplifying assumption).
        """
        self.risk_free_rate = risk_free_rate
    
    def compute(
        self,
        daily_returns: list[float],
        annualized_return: Optional[float] = None,
    ) -> RiskMetrics:
        """
        Compute risk metrics from daily returns.
        
        Args:
            daily_returns: List of daily returns as decimals
            annualized_return: Pre-computed annualized return for Sharpe ratio
            
        Returns:
            RiskMetrics with volatility, Sharpe ratio, drawdown, and VaR
        """
        if not daily_returns:
            return RiskMetrics()
        
        returns_arr = np.array(daily_returns, dtype=np.float64)
        
        # Compute volatility
        daily_vol = self._compute_daily_volatility(returns_arr)
        annual_vol = self._annualize_volatility(daily_vol)
        
        # Compute Sharpe ratio if we have annualized return
        sharpe = None
        if annualized_return is not None and annual_vol > 0:
            sharpe = self._compute_sharpe_ratio(annualized_return, annual_vol)
        
        # Compute max drawdown
        max_dd = self._compute_max_drawdown(returns_arr)
        
        # Compute Value at Risk
        var_95 = self._compute_var(returns_arr, confidence=0.95)
        
        return RiskMetrics(
            volatility=float(annual_vol),
            daily_volatility=float(daily_vol),
            sharpe_ratio=sharpe,
            max_drawdown=float(max_dd),
            var_95=float(var_95) if var_95 is not None else None,
        )
    
    def _compute_daily_volatility(self, returns: np.ndarray) -> float:
        """
        Compute daily volatility (standard deviation of returns).
        
        Uses N-1 degrees of freedom (sample standard deviation).
        """
        if len(returns) < 2:
            return 0.0
        return float(np.std(returns, ddof=1))
    
    def _annualize_volatility(self, daily_vol: float) -> float:
        """
        Annualize daily volatility using square-root-of-time rule.
        
        Annual Vol = Daily Vol * sqrt(252)
        
        Note: This assumes returns are IID, which may not hold in practice.
        """
        return daily_vol * np.sqrt(self.TRADING_DAYS_PER_YEAR)
    
    def _compute_sharpe_ratio(
        self, 
        annualized_return: float, 
        annualized_vol: float
    ) -> float:
        """
        Compute Sharpe ratio.
        
        Sharpe = (Return - Risk Free Rate) / Volatility
        
        Higher is better; above 1.0 is generally considered good.
        """
        excess_return = annualized_return - self.risk_free_rate
        return float(excess_return / annualized_vol)
    
    def _compute_max_drawdown(self, returns: np.ndarray) -> float:
        """
        Compute maximum drawdown from return series.
        
        Drawdown = (Peak - Trough) / Peak
        
        Returns the worst (most negative) drawdown as a positive number.
        """
        if len(returns) == 0:
            return 0.0
        
        # Convert returns to cumulative wealth index
        # Start with 1.0 and compound the returns
        cumulative = np.cumprod(1 + returns)
        
        # Track running maximum
        running_max = np.maximum.accumulate(cumulative)
        
        # Calculate drawdown at each point
        drawdowns = (running_max - cumulative) / running_max
        
        # Return maximum drawdown
        return float(np.max(drawdowns))
    
    def _compute_var(
        self, 
        returns: np.ndarray, 
        confidence: float = 0.95
    ) -> Optional[float]:
        """
        Compute Value at Risk using historical simulation.
        
        VaR_95 answers: "What's the worst loss in 95% of days?"
        
        Uses empirical quantile - simple but effective for daily VaR.
        For more sophisticated approaches, consider parametric or
        Monte Carlo VaR.
        
        Args:
            returns: Daily return series
            confidence: Confidence level (0.95 = 95%)
            
        Returns:
            VaR as a positive number (loss magnitude)
        """
        if len(returns) < 20:  # Need sufficient history
            return None
        
        # VaR is the (1-confidence) quantile
        # Negate to express as positive loss
        var = -np.percentile(returns, (1 - confidence) * 100)
        return float(var)
