from decimal import Decimal
from sqlalchemy import Column, Integer, Numeric, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db.base import Base, TimestampMixin


class PortfolioPosition(Base, TimestampMixin):
    """Junction table linking portfolios to positions with weights"""
    __tablename__ = "portfolio_positions"
    __table_args__ = (UniqueConstraint("portfolio_id", "position_id", name="uq_portfolio_position"),)
    
    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False, index=True)
    position_id = Column(Integer, ForeignKey("positions.id", ondelete="CASCADE"), nullable=False, index=True)
    weight = Column(Numeric(precision=10, scale=6), nullable=False, default=Decimal("0"))
    
    portfolio = relationship("Portfolio", back_populates="portfolio_positions")
    position = relationship("Position", back_populates="portfolio_positions")
    
    def __repr__(self):
        return f"<PortfolioPosition(p={self.portfolio_id}, pos={self.position_id}, w={self.weight})>"
    
    @property
    def weight_percentage(self) -> float:
        return float(self.weight) * 100
