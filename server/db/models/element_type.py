from sqlalchemy import Column, Integer, Numeric, String
from server.db.base import Base

class ElementType(Base):
    __tablename__ = "element_types"

    id = Column(Integer, primary_key=True, index=True)
    length = Column(Numeric(6, 2), nullable=False)
    width = Column(Numeric(6, 2), nullable=False)
    height = Column(Numeric(6, 2), nullable=False, default=0)
    zone_length = Column(Numeric(6, 2), nullable=False, default=0)
    zone_width = Column(Numeric(6, 2), nullable=False, default=0)
    title = Column(String)
    description = Column(String)