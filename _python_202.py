from celery import Task
import json
import asyncio
from tasks.celery_app import celery_app
from models.job import JobStatus, JobType
from repositories.job_repository import JobRepository
from core.database import get_db_session
from core.exceptions import PermanentJobError
from tasks.handlers.word_stats import process_word_stats
from tasks.handlers.word_stats_compare import process_word_stats_compare

class BaseJobTask(Task):
    _job_repo = None
    
    @property
    def job_repository(self):
        if self._job_repo is None:
            self._job_repo = JobRepository()
        return self._job_repo
    
    async def update_job_status(self, job_id, status, result=None, error=None):
        async with get_db_session() as session:
            repo = JobRepository(session)
            if result is not None:
                result = json.dumps(result)
            await repo.update(job_id, status, result, error)
    
    def run_sync(self, job_id, payload):
        try:
            # Определяем тип задачи
            async with get_db_session() as session:
                repo = JobRepository(session)
                job = await repo.get_by_id(job_id)
                if not job:
                    raise Exception("Job not found")
                
                job_type = job.get("type")
                
                if job_type == JobType.WORD_STATS.value:
                    result = asyncio.run(process_word_stats(job_id, payload, repo))
                elif job_type == JobType.WORD_STATS_COMPARE.value:
                    result = asyncio.run(process_word_stats_compare(job_id, payload, repo))
                else:
                    raise Exception(f"Unknown job type: {job_type}")
                
                # Обновляем статус в БД
                asyncio.run(self.update_job_status(job_id, JobStatus.DONE, result))
                return result
                
        except PermanentJobError as e:
            asyncio.run(self.update_job_status(job_id, JobStatus.ERROR, error=str(e)))
            raise
        except Exception as e:
            asyncio.run(self.update_job_status(job_id, JobStatus.ERROR, error=str(e)))
            raise

@celery_app.task(base=BaseJobTask, bind=True, name="process_job")
def process_job_task(self, job_id: str, payload: dict):
    return self.run_sync(job_id, payload)