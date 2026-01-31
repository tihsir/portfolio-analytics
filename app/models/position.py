from decimal import Decimal
from sqlalchemy import Column, Integer, Numeric, ForeignKey
from sqlalchemy.orm import relationship

from app.db.base import Base, TimestampMixin


class Position(Base, TimestampMixin):
    __tablename__ = "positions"
    
    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True)
    quantity = Column(Numeric(precision=18, scale=8), nullable=False, default=Decimal("0"))
    cost_basis = Column(Numeric(precision=18, scale=4), nullable=False, default=Decimal("0"))
    
    asset = relationship("Asset", back_populates="positions")
    portfolio_positions = relationship("PortfolioPosition", back_populates="position", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Position(asset={self.asset_id}, qty={self.quantity})>"
    
    @property
    def is_long(self) -> bool:
        return self.quantity > 0
    
    @property
    def is_short(self) -> bool:
        return self.quantity < 0
    
    def market_value(self, current_price: Decimal) -> Decimal:
        return Decimal(str(self.quantity)) * Decimal(str(current_price))
    
    def unrealized_pnl(self, current_price: Decimal) -> Decimal:
        return (Decimal(str(current_price)) - Decimal(str(self.cost_basis))) * Decimal(str(self.quantity))
