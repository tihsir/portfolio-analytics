"""
Portfolio management endpoints.

CRUD operations for portfolios and their positions.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.services import PortfolioService
from app.api.schemas import (
    PortfolioCreate,
    PortfolioResponse,
    PortfolioDetailResponse,
    PositionAdd,
    PositionUpdate,
    PositionResponse,
)

router = APIRouter(prefix="/portfolios", tags=["portfolios"])


@router.post("/", response_model=PortfolioResponse, status_code=status.HTTP_201_CREATED)
def create_portfolio(
    data: PortfolioCreate,
    db: Session = Depends(get_db),
):
    """
    Create a new portfolio.
    
    Returns the created portfolio with its assigned ID.
    """
    service = PortfolioService(db)
    portfolio = service.create(name=data.name, description=data.description)
    return portfolio


@router.get("/", response_model=list[PortfolioResponse])
def list_portfolios(db: Session = Depends(get_db)):
    """
    List all portfolios.
    
    Returns a list of portfolio summaries (without positions).
    """
    service = PortfolioService(db)
    return service.list_all()


@router.get("/{portfolio_id}", response_model=PortfolioDetailResponse)
def get_portfolio(
    portfolio_id: int,
    db: Session = Depends(get_db),
):
    """
    Get portfolio by ID with all positions.
    
    Returns portfolio details including all positions and their weights.
    """
    service = PortfolioService(db)
    portfolio = service.get(portfolio_id)
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Portfolio {portfolio_id} not found",
        )
    
    # Build position responses
    positions = []
    for pp in portfolio.portfolio_positions:
        pos = pp.position
        asset = pos.asset
        positions.append(PositionResponse(
            asset_ticker=asset.ticker,
            asset_name=asset.name,
            asset_class=asset.asset_class,
            quantity=float(pos.quantity),
            cost_basis=float(pos.cost_basis),
            weight=float(pp.weight),
            weight_pct=float(pp.weight) * 100,
        ))
    
    return PortfolioDetailResponse(
        id=portfolio.id,
        name=portfolio.name,
        description=portfolio.description,
        positions=positions,
        total_weight=portfolio.total_weight,
    )


@router.post("/{portfolio_id}/positions", response_model=PositionResponse, status_code=status.HTTP_201_CREATED)
def add_position(
    portfolio_id: int,
    data: PositionAdd,
    db: Session = Depends(get_db),
):
    """
    Add a position to a portfolio.
    
    Creates a new position with the specified asset, quantity, cost basis, and weight.
    """
    service = PortfolioService(db)
    
    try:
        pp = service.add_position(
            portfolio_id=portfolio_id,
            asset_id=data.asset_id,
            quantity=data.quantity,
            cost_basis=data.cost_basis,
            weight=data.weight,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    
    # Reload to get asset info
    db.refresh(pp)
    pos = pp.position
    asset = pos.asset
    
    return PositionResponse(
        asset_ticker=asset.ticker,
        asset_name=asset.name,
        asset_class=asset.asset_class,
        quantity=float(pos.quantity),
        cost_basis=float(pos.cost_basis),
        weight=float(pp.weight),
        weight_pct=float(pp.weight) * 100,
    )


@router.patch("/{portfolio_id}/positions/{ticker}")
def update_position(
    portfolio_id: int,
    ticker: str,
    data: PositionUpdate,
    db: Session = Depends(get_db),
):
    """
    Update a position's weight.
    
    Modifies the weight of an existing position in the portfolio.
    """
    service = PortfolioService(db)
    pp = service.update_position_weight(portfolio_id, ticker, data.weight)
    
    if not pp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Position {ticker} not found in portfolio {portfolio_id}",
        )
    
    return {"message": f"Updated {ticker} weight to {data.weight}"}


@router.delete("/{portfolio_id}/positions/{ticker}", status_code=status.HTTP_204_NO_CONTENT)
def remove_position(
    portfolio_id: int,
    ticker: str,
    db: Session = Depends(get_db),
):
    """
    Remove a position from a portfolio.
    
    Deletes the position and its link to the portfolio.
    """
    service = PortfolioService(db)
    removed = service.remove_position(portfolio_id, ticker)
    
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Position {ticker} not found in portfolio {portfolio_id}",
        )


@router.delete("/{portfolio_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_portfolio(
    portfolio_id: int,
    db: Session = Depends(get_db),
):
    """
    Delete a portfolio and all its positions.
    """
    service = PortfolioService(db)
    deleted = service.delete(portfolio_id)
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Portfolio {portfolio_id} not found",
        )
