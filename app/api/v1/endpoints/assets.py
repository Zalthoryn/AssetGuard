from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List

from app.core.database import get_db
from app.domain import models, schemas
from app.services.moex import moex_service

router = APIRouter()

@router.get("/search", response_model=List[schemas.AssetBase])
async def search_assets_external(query: str):
    """
    Search assets in MOEX (External API proxy).
    """
    results = await moex_service.search_assets(query)
    return results

@router.get("/price/{symbol}", response_model=schemas.MoexPriceResponse)
async def get_asset_price(symbol: str):
    """
    Get current price for an asset from MOEX.
    """
    price = await moex_service.get_stock_price(symbol)
    if price is None:
        raise HTTPException(status_code=404, detail="Price not found or asset invalid")
    return {"symbol": symbol, "price": price}

@router.post("/", response_model=schemas.AssetResponse)
async def create_asset(asset: schemas.AssetCreate, db: AsyncSession = Depends(get_db)):
    """
    Manually add an asset to the database.
    """
    db_asset = models.Asset(symbol=asset.symbol, name=asset.name, type=asset.type)
    db.add(db_asset)
    await db.commit()
    await db.refresh(db_asset)
    return db_asset

@router.get("/", response_model=List[schemas.AssetResponse])
async def list_assets(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    """
    List assets in local database.
    """
    result = await db.execute(select(models.Asset).offset(skip).limit(limit))
    assets = result.scalars().all()
    return assets
