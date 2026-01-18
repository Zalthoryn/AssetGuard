from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional, List
from datetime import datetime
from enum import Enum

class AssetType(str, Enum):
    STOCK = "stock"
    BOND = "bond"
    CRYPTO = "crypto"

# User Schemas
class UserBase(BaseModel):
    email: EmailStr

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

# Asset Schemas
class AssetBase(BaseModel):
    symbol: str
    name: str
    type: str

class AssetCreate(AssetBase):
    pass

class AssetResponse(AssetBase):
    id: int
    
    model_config = ConfigDict(from_attributes=True)

# Watchlist Schemas
class WatchlistItemCreate(BaseModel):
    symbol: str # User sends symbol, backend finds or creates Asset

class WatchlistItemResponse(BaseModel):
    id: int
    asset: AssetResponse
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class AlertResponse(BaseModel):
    id: int
    asset: AssetResponse
    target_price: float
    condition: str
    is_active: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

# MOEX Response
class MoexPriceResponse(BaseModel):
    symbol: str
    price: Optional[float]
