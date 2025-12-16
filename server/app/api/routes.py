from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..db.database import get_db
from ..db import models

router = APIRouter(tags=["Jobs"])

@router.get("/jobs")
def get_stored_jobs(db: Session = Depends(get_db)):
    # Just fetch everything from the DB and show it
    jobs = db.query(models.Job).all()
    return jobs