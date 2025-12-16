from sqlalchemy import Column, Integer, String
from .database import Base

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    company = Column(String)
    location = Column(String)
    experience = Column(String)
    salary = Column(String)
    apply_link = Column(String)
    role = Column(String)
    unique_hash = Column(String, unique=True) # Prevents duplicates
    source = Column(String)