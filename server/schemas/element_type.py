from typing import Optional

from pydantic import BaseModel, Field


class ElementTypeResponse(BaseModel):
    id: int
    title: str
    length: float
    width: float
    height: float
    zone_length: float
    zone_width: float
    description: Optional[str] = None

    class Config:
        from_attributes = True


class ElementTypeCreate(BaseModel):
    title: str
    length: float = Field(gt=0, le=9999.99)
    width: float = Field(gt=0, le=9999.99)
    height: float = Field(default=0, ge=0, le=9999.99)
    zone_length: float = Field(default=0, ge=0, le=9999.99)
    zone_width: float = Field(default=0, ge=0, le=9999.99)
    description: Optional[str] = None