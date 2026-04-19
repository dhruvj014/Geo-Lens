from sqlalchemy import Column, Integer, String, Float, Text, DateTime, Index
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from geoalchemy2 import Geography
from datetime import datetime, timezone
from app.database import Base


class Venue(Base):
    __tablename__ = "venues"

    id = Column(Integer, primary_key=True, index=True)
    place_id = Column(String(255), unique=True, nullable=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(100), nullable=False, index=True)
    address = Column(Text, nullable=True)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    geom = Column(Geography(geometry_type="POINT", srid=4326), nullable=False)
    rating = Column(Float, default=0.0)
    price_level = Column(Integer, default=1)
    embedding = Column(ARRAY(Float), nullable=True)
    metadata_ = Column("metadata", JSONB, default=dict)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("idx_venues_category", "category"),
        Index("idx_venues_geom", "geom", postgresql_using="gist"),
    )
