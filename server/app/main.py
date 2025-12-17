from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api.routes import router
from .db.database import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Job Aggregator API")

# CORS (REQUIRED for Next.js)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://job-finder-ai-rngm.vercel.app",
        "https://preview-deploy-url.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")