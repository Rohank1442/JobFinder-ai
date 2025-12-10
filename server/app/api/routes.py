from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..db.database import get_db
from ..db import crud, models
from ..scraper.linkedin_scraper import scrape_linkedin_jobs

router = APIRouter()

@router.get("/search")
def search_jobs(role: str, db: Session = Depends(get_db)):
    # Check DB first
    jobs = crud.get_jobs_by_role(db, role)
    if not jobs:
        # If DB empty, scrape
        scraped_jobs = scrape_linkedin_jobs(role)
        for job_data in scraped_jobs:
            # Create unique_hash here (e.g., hash of title+company+link)
            import hashlib
            unique_hash = hashlib.sha256((job_data["title"] + job_data["company"] + job_data["apply_link"]).encode()).hexdigest()
            job = models.Job(
                title=job_data["title"],
                company=job_data["company"],
                apply_link=job_data["apply_link"],
                unique_hash=unique_hash,
                source="linkedin"
            )
            crud.create_job(db, job)
        jobs = crud.get_jobs_by_role(db, role)
    return jobs