from typing import Optional

from pydantic import BaseModel, Field, model_validator


class ElementCreate(BaseModel):
    project_id: int
    element_type_id: int
    x: float
    y: float
    title: str
    color: str
    # Габариты в метрах. Если не переданы — берутся из типа оборудования (снимок).
    length: Optional[float] = Field(default=None, gt=0, le=9999.99)
    width: Optional[float] = Field(default=None, gt=0, le=9999.99)
    height: Optional[float] = Field(default=None, ge=0, le=9999.99)
    vertices: Optional[list] = None


class ElementResponse(BaseModel):
    id: int
    element_type_id: int
    x: float
    y: float
    title: str
    color: str
    length: float
    width: float
    height: float
    vertices: Optional[list] = None

    class Config:
        from_attributes = True


class ElementMove(BaseModel):
    id: int
    x: float
    y: float


class ElementResize(BaseModel):
    """Частичное изменение габаритов: передаются только меняемые поля."""
    id: int
    length: Optional[float] = Field(default=None, gt=0, le=9999.99)
    width: Optional[float] = Field(default=None, gt=0, le=9999.99)
    height: Optional[float] = Field(default=None, ge=0, le=9999.99)

    @model_validator(mode="after")
    def at_least_one_dimension(self):
        if self.length is None and self.width is None and self.height is None:
            raise ValueError("Передайте хотя бы один габарит: length, width или height")
        return self


class ElementRename(BaseModel):
    id: int
    title: str


class ElementRecolor(BaseModel):
    id: int
    color: str