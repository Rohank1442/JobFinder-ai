from .models import Job
from sqlalchemy.orm import Session

def create_job(db: Session, job: Job):
    existing = db.query(Job).filter(Job.unique_hash == job.unique_hash).first()
    if existing:
        return existing
    db.add(job)
    db.commit()
    db.refresh(job)
    return job

def get_jobs_by_role(db: Session, role_query: str):
    return db.query(Job).filter(Job.title.ilike(f"%{role_query}%")).all()