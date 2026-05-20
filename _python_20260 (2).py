from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import uuid
import json
from models.job import JobType, JobStatus
from repositories.job_repository import JobRepository
from core.database import get_db_session
from tasks.worker import process_job_task

router = APIRouter(prefix="/api/jobs", tags=["jobs"])

class CreateJobRequest(BaseModel):
    type: JobType
    payload: Optional[Dict[str, Any]] = None

class JobResponse(BaseModel):
    id: str
    type: str
    status: str
    payload: Optional[Dict[str, Any]] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: str
    updated_at: Optional[str] = None

@router.post("/", response_model=JobResponse)
async def create_job(request: CreateJobRequest, background_tasks: BackgroundTasks):
    async with get_db_session() as session:
        repo = JobRepository(session)
        job_id = uuid.uuid4()
        
        job_data = {
            "id": job_id,
            "type": request.type.value,
            "status": JobStatus.PENDING.value,
            "payload": json.dumps(request.payload) if request.payload else None,
        }
        
        await repo.create(job_data)
        
        # Отправляем задачу в Celery
        background_tasks.add_task(
            process_job_task.delay,
            str(job_id),
            request.payload
        )
        
        return JobResponse(
            id=str(job_id),
            type=request.type.value,
            status=JobStatus.PENDING.value,
            payload=request.payload,
            result=None,
            error=None,
            created_at=job_data["created_at"].isoformat() if hasattr(job_data, "created_at") else "",
            updated_at=None
        )

@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: str):
    async with get_db_session() as session:
        repo = JobRepository(session)
        job = await repo.get_by_id(job_id)
        
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        return JobResponse(
            id=str(job["id"]),
            type=job["type"],
            status=job["status"],
            payload=json.loads(job["payload"]) if job["payload"] else None,
            result=json.loads(job["result"]) if job["result"] else None,
            error=job["error"],
            created_at=job["created_at"].isoformat(),
            updated_at=job["updated_at"].isoformat() if job["updated_at"] else None
        )