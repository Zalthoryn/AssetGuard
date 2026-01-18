import asyncio
from app.worker import celery_app
from app.services.moex import moex_service
from app.core.database import AsyncSessionLocal
from app.domain.models import Asset, Alert, User, Watchlist
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

# Helper to run async code in Celery
def run_async(coro):
    loop = asyncio.get_event_loop()
    return loop.run_until_complete(coro)

@celery_app.task
def check_prices_task():
    """
    Periodic task to check prices for assets in database and trigger alerts.
    """
    async def _check_prices():
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Asset).join(Watchlist).group_by(Asset.id)
            )
            assets = result.scalars().all()
            
            for asset in assets:
                price = await moex_service.get_stock_price(asset.symbol)
                if price is None:
                    continue
                
                if asset.last_price is not None and asset.last_price > 0:
                    change = abs(price - asset.last_price) / asset.last_price
                    if change >= 0.0001:
                        stmt = (
                            select(Watchlist)
                            .where(Watchlist.asset_id == asset.id)
                            .options(selectinload(Watchlist.user))
                        )
                        wl_res = await db.execute(stmt)
                        watchlist_entries = wl_res.scalars().all()

                        for entry in watchlist_entries:
                            alert = Alert(
                                user_id=entry.user_id,
                                asset_id=asset.id,
                                target_price=price,
                                condition="change>=0.01%",
                                is_active=True,
                            )
                            db.add(alert)

                asset.last_price = price

            await db.commit()

    # Create a new loop for the task execution
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(_check_prices())
    loop.close()

@celery_app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    # Call check_prices_task every 60 seconds
    sender.add_periodic_task(60.0, check_prices_task.s(), name='check-prices-every-minute')
