from sqlalchemy.orm import Session
from . import models

def get_jobs_by_role(db: Session, role: str):
    return db.query(models.Job).filter(models.Job.role == role).all()


def get_job_by_hash(db: Session, unique_hash: str):
    return db.query(models.Job).filter(
        models.Job.unique_hash == unique_hash
    ).first()


def create_job(db: Session, job: models.Job):
    db.add(job)
    db.commit()
    db.refresh(job)
    return job