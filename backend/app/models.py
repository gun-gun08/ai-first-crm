"""ORM models: the HCP directory and logged Interactions."""
from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text

from .database import Base


class HCP(Base):
    """A Healthcare Professional in the field rep's directory."""

    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    specialty = Column(String(255), nullable=True)
    hospital = Column(String(255), nullable=True)


class Interaction(Base):
    """A logged interaction with an HCP.

    The full structured form is stored as JSON text so the schema stays
    flexible as fields evolve; key fields are also denormalised for querying.
    """

    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_name = Column(String(255), nullable=True, index=True)
    interaction_type = Column(String(100), nullable=True)
    date = Column(String(20), nullable=True)
    sentiment = Column(String(20), nullable=True)
    payload = Column(Text, nullable=False)  # JSON blob of the entire form
    created_at = Column(DateTime, default=datetime.utcnow)
