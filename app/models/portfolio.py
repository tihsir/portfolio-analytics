from sqlalchemy import Column, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.base import Base, TimestampMixin


class Portfolio(Base, TimestampMixin):
    __tablename__ = "portfolios"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    portfolio_positions = relationship("PortfolioPosition", back_populates="portfolio", 
                                        cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Portfolio({self.id}: {self.name})>"
    
    @property
    def total_weight(self) -> float:
        return sum(float(pp.weight) for pp in self.portfolio_positions)
