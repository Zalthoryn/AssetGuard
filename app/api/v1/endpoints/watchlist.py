from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.api import deps
from app.core.database import get_db
from app.domain import models, schemas
from app.services.moex import moex_service

router = APIRouter()

@router.get("/", response_model=List[schemas.WatchlistItemResponse])
async def read_watchlist(
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_user),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Retrieve current user's watchlist.
    """
    # Eager load asset data
    stmt = (
        select(models.Watchlist)
        .where(models.Watchlist.user_id == current_user.id)
        .options(selectinload(models.Watchlist.asset))
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    return result.scalars().all()

@router.post("/", response_model=schemas.WatchlistItemResponse)
async def add_to_watchlist(
    item_in: schemas.WatchlistItemCreate,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_user),
) -> Any:
    """
    Add an asset to watchlist. 
    If asset doesn't exist in local DB, fetch from MOEX and create it.
    """
    # 1. Check if asset exists locally
    stmt = select(models.Asset).where(models.Asset.symbol == item_in.symbol)
    result = await db.execute(stmt)
    asset = result.scalars().first()

    if not asset:
        # 2. If not, try to find in MOEX
        # Since search returns list, we assume user knows the exact symbol or we take first
        # Ideally, we should have a "sync_asset" helper
        moex_results = await moex_service.search_assets(item_in.symbol)
        
        # Simple match: look for exact match in results, or just take first
        found = False
        target_asset_data = None
        for m_res in moex_results:
             if m_res['symbol'] == item_in.symbol:
                 target_asset_data = m_res
                 found = True
                 break
        
        if not found and moex_results:
             target_asset_data = moex_results[0] # Fallback to first result
        
        if not target_asset_data:
            raise HTTPException(status_code=404, detail="Asset not found in MOEX")

        # Create Asset
        asset = models.Asset(
            symbol=target_asset_data['symbol'],
            name=target_asset_data['name'],
            type=target_asset_data['type']
        )
        db.add(asset)
        await db.commit()
        await db.refresh(asset)

    # 3. Check if already in watchlist
    stmt = select(models.Watchlist).where(
        models.Watchlist.user_id == current_user.id,
        models.Watchlist.asset_id == asset.id
    )
    result = await db.execute(stmt)
    if result.scalars().first():
        raise HTTPException(status_code=400, detail="Asset already in watchlist")

    # 4. Add to watchlist
    watchlist_item = models.Watchlist(user_id=current_user.id, asset_id=asset.id)
    db.add(watchlist_item)
    await db.commit()
    await db.refresh(watchlist_item)
    
    # Reload to get asset relationship
    stmt = (
        select(models.Watchlist)
        .where(models.Watchlist.id == watchlist_item.id)
        .options(selectinload(models.Watchlist.asset))
    )
    result = await db.execute(stmt)
    return result.scalars().first()

@router.delete("/{asset_symbol}", response_model=schemas.WatchlistItemResponse)
async def remove_from_watchlist(
    asset_symbol: str,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_user),
) -> Any:
    """
    Remove an item from watchlist by asset symbol.
    """
    # Find asset id first
    stmt = select(models.Asset).where(models.Asset.symbol == asset_symbol)
    result = await db.execute(stmt)
    asset = result.scalars().first()
    
    if not asset:
         raise HTTPException(status_code=404, detail="Asset not found")

    stmt = select(models.Watchlist).where(
        models.Watchlist.user_id == current_user.id,
        models.Watchlist.asset_id == asset.id
    )
    result = await db.execute(stmt)
    item = result.scalars().first()
    
    if not item:
        raise HTTPException(status_code=404, detail="Item not in watchlist")

    await db.delete(item)
    await db.commit()
    return item

@router.get("/alerts", response_model=List[schemas.AlertResponse])
async def read_alerts(
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_user),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    stmt = (
        select(models.Alert)
        .where(models.Alert.user_id == current_user.id)
        .options(selectinload(models.Alert.asset))
        .offset(skip)
        .limit(limit)
        .order_by(models.Alert.created_at.desc())
    )
    result = await db.execute(stmt)
    return result.scalars().all()
