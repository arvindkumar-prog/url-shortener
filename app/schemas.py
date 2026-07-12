from pydantic import BaseModel, HttpUrl, field_validator
from typing import Optional
from datetime import datetime

# User schemas
class UserCreate(BaseModel):
    email: str
    password: str

    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must have at least one uppercase letter")
        return v

class UserResponse(BaseModel):
    id: int
    email: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

# Token schemas
class Token(BaseModel):
    access_token: str
    token_type: str

# URL schemas
class URLCreate(BaseModel):
    original_url: str
    custom_code: Optional[str] = None

    @field_validator("original_url")
    @classmethod
    def validate_url(cls, v):
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v

class URLResponse(BaseModel):
    id: int
    original_url: str
    short_code: str
    short_url: str
    clicks: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class URLStats(BaseModel):
    short_code: str
    original_url: str
    clicks: int
    created_at: datetime
    is_active: bool