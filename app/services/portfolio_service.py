"""
Portfolio service for portfolio CRUD operations.

Handles creation, retrieval, and modification of portfolios
and their positions.
"""

from typing import Optional
from decimal import Decimal
from sqlalchemy.orm import Session, joinedload

from app.models import Portfolio, Position, PortfolioPosition, Asset


class PortfolioService:
    """
    Service for portfolio management operations.
    
    Provides business logic for:
    - Creating portfolios
    - Adding/updating/removing positions
    - Retrieving portfolios with positions loaded
    """
    
    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db
    
    def create(self, name: str, description: Optional[str] = None) -> Portfolio:
        """
        Create a new portfolio.
        
        Args:
            name: Portfolio name
            description: Optional description
            
        Returns:
            Created Portfolio instance
        """
        portfolio = Portfolio(name=name, description=description)
        self.db.add(portfolio)
        self.db.commit()
        self.db.refresh(portfolio)
        return portfolio
    
    def get(self, portfolio_id: int) -> Optional[Portfolio]:
        """
        Get portfolio by ID with positions eagerly loaded.
        
        Args:
            portfolio_id: Portfolio ID
            
        Returns:
            Portfolio with positions loaded, or None if not found
        """
        return (
            self.db.query(Portfolio)
            .options(
                joinedload(Portfolio.portfolio_positions)
                .joinedload(PortfolioPosition.position)
                .joinedload(Position.asset)
            )
            .filter(Portfolio.id == portfolio_id)
            .first()
        )
    
    def list_all(self) -> list[Portfolio]:
        """
        List all portfolios.
        
        Returns:
            List of all portfolios (without positions loaded)
        """
        return self.db.query(Portfolio).all()
    
    def add_position(
        self,
        portfolio_id: int,
        asset_id: int,
        quantity: float,
        cost_basis: float,
        weight: float,
    ) -> PortfolioPosition:
        """
        Add a position to a portfolio.
        
        Creates both a Position and PortfolioPosition linking them.
        
        Args:
            portfolio_id: Portfolio ID
            asset_id: Asset ID
            quantity: Number of shares/units
            cost_basis: Average cost per unit
            weight: Portfolio allocation weight (0.0 to 1.0)
            
        Returns:
            Created PortfolioPosition
            
        Raises:
            ValueError: If portfolio or asset not found
        """
        # Verify portfolio exists
        portfolio = self.db.query(Portfolio).filter(Portfolio.id == portfolio_id).first()
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")
        
        # Verify asset exists
        asset = self.db.query(Asset).filter(Asset.id == asset_id).first()
        if not asset:
            raise ValueError(f"Asset {asset_id} not found")
        
        # Create position
        position = Position(
            asset_id=asset_id,
            quantity=Decimal(str(quantity)),
            cost_basis=Decimal(str(cost_basis)),
        )
        self.db.add(position)
        self.db.flush()  # Get position.id
        
        # Create portfolio-position link
        pp = PortfolioPosition(
            portfolio_id=portfolio_id,
            position_id=position.id,
            weight=Decimal(str(weight)),
        )
        self.db.add(pp)
        self.db.commit()
        self.db.refresh(pp)
        
        return pp
    
    def update_position_weight(
        self,
        portfolio_id: int,
        asset_ticker: str,
        new_weight: float,
    ) -> Optional[PortfolioPosition]:
        """
        Update the weight of an existing position.
        
        Args:
            portfolio_id: Portfolio ID
            asset_ticker: Asset ticker symbol
            new_weight: New weight value
            
        Returns:
            Updated PortfolioPosition or None if not found
        """
        # Find the portfolio position
        pp = (
            self.db.query(PortfolioPosition)
            .join(Position)
            .join(Asset)
            .filter(
                PortfolioPosition.portfolio_id == portfolio_id,
                Asset.ticker == asset_ticker,
            )
            .first()
        )
        
        if not pp:
            return None
        
        pp.weight = Decimal(str(new_weight))
        self.db.commit()
        self.db.refresh(pp)
        return pp
    
    def remove_position(
        self,
        portfolio_id: int,
        asset_ticker: str,
    ) -> bool:
        """
        Remove a position from a portfolio.
        
        Args:
            portfolio_id: Portfolio ID
            asset_ticker: Asset ticker symbol
            
        Returns:
            True if removed, False if not found
        """
        pp = (
            self.db.query(PortfolioPosition)
            .join(Position)
            .join(Asset)
            .filter(
                PortfolioPosition.portfolio_id == portfolio_id,
                Asset.ticker == asset_ticker,
            )
            .first()
        )
        
        if not pp:
            return False
        
        # Also delete the position
        position = pp.position
        self.db.delete(pp)
        self.db.delete(position)
        self.db.commit()
        return True
    
    def delete(self, portfolio_id: int) -> bool:
        """
        Delete a portfolio and all its positions.
        
        Args:
            portfolio_id: Portfolio ID
            
        Returns:
            True if deleted, False if not found
        """
        portfolio = self.db.query(Portfolio).filter(Portfolio.id == portfolio_id).first()
        if not portfolio:
            return False
        
        self.db.delete(portfolio)
        self.db.commit()
        return True
