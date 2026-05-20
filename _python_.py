from fastapi import FastAPI
from routes import jobs
from core.config import settings

app = FastAPI(title="Celery Redis Job Processor")

app.include_router(jobs.router)

@app.get("/")
async def root():
    return {"message": "Job Processor API", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy"}