from sqlalchemy import Column, Integer, ForeignKey, Numeric, String, JSON, JSON
from sqlalchemy.orm import relationship
from server.db.base import Base

class Element(Base):
    __tablename__ = "elements"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False)
    element_type_id = Column(Integer, ForeignKey("element_types.id"), index=True, nullable=False)
    x = Column(Numeric(8, 2), nullable=False)
    y = Column(Numeric(8, 2), nullable=False)
    length = Column(Numeric(6, 2), nullable=False)
    width = Column(Numeric(6, 2), nullable=False)
    height = Column(Numeric(6, 2), nullable=False, default=0)
    vertices = Column(JSON, nullable=True)  # [[x, y], ...] в метрах; NULL = прямоугольник
    title = Column(String)
    color = Column(String)

    project = relationship("Project", back_populates="elements")