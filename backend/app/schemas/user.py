from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    has_preferences: bool = False
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class InteractionCreate(BaseModel):
    venue_id: int
    interaction_type: str  # view, like, visit, review
    rating: Optional[float] = None


class InteractionResponse(BaseModel):
    id: int
    user_id: int
    venue_id: int
    interaction_type: str
    rating: Optional[float] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
