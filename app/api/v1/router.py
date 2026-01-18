from fastapi import APIRouter
from app.api.v1.endpoints import assets, auth, watchlist

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(assets.router, prefix="/assets", tags=["assets"])
api_router.include_router(watchlist.router, prefix="/watchlist", tags=["watchlist"])
