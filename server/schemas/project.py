from typing import Optional, Literal

from pydantic import BaseModel, Field

Role = Literal["admin", "engineer", "viewer"]


class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    width: float = Field(default=50.0, ge=0, le=999999.99)
    length: float = Field(default=50.0, ge=0, le=999999.99)


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    width: float
    length: float
    owner_id: int
    my_role: Optional[Role] = None  # заполняется эндпоинтом; None у list-ответов

    class Config:
        from_attributes = True


class ProjectResize(BaseModel):
    id: int
    width: float = Field(gt=0, le=999999.99)
    length: float = Field(gt=0, le=999999.99)


class ProjectRename(BaseModel):
    id: int
    name: str
    description: str