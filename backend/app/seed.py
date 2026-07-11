"""Seed the HCP directory so the search_hcp tool has data to work with."""
from .database import Base, SessionLocal, engine
from .models import HCP

SEED_HCPS = [
    {"name": "Dr. John Smith", "specialty": "Cardiology", "hospital": "St. Mary's Hospital"},
    {"name": "Dr. John Doe", "specialty": "Oncology", "hospital": "City General Hospital"},
    {"name": "Dr. Emily Carter", "specialty": "Neurology", "hospital": "Riverside Medical Center"},
    {"name": "Dr. Raj Patel", "specialty": "Endocrinology", "hospital": "Sunrise Clinic"},
    {"name": "Dr. Sarah Lee", "specialty": "Pediatrics", "hospital": "Children's Hospital"},
    {"name": "Dr. Michael Brown", "specialty": "Dermatology", "hospital": "Lakeview Hospital"},
    {"name": "Dr. Ananya Rao", "specialty": "Pulmonology", "hospital": "Green Valley Hospital"},
    {"name": "Dr. David Wilson", "specialty": "Gastroenterology", "hospital": "Metro Health"},
]


def init_db_and_seed():
    """Create tables and seed HCPs if the directory is empty."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(HCP).count() == 0:
            db.add_all([HCP(**h) for h in SEED_HCPS])
            db.commit()
    finally:
        db.close()
