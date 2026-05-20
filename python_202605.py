import json
import uuid
from typing import Dict, List, Any
from core.exceptions import PermanentJobError
from repositories.job_repository import JobRepository
from models.job import JobType, JobStatus

def validate_payload(payload: dict) -> tuple[str, str]:
    """
    Валидация payload для задачи WORD_STATS_COMPARE
    
    Returns:
        tuple[str, str]: (left_job_id, right_job_id)
    
    Raises:
        PermanentJobError: при ошибках валидации
    """
    if payload is None:
        raise PermanentJobError("WORD_STATS_COMPARE requires payload")
    
    left_job_id = payload.get("left_job_id")
    right_job_id = payload.get("right_job_id")
    
    if left_job_id is None or right_job_id is None:
        raise PermanentJobError("WORD_STATS_COMPARE requires left_job_id and right_job_id in payload")
    
    try:
        left_uuid = uuid.UUID(str(left_job_id))
        right_uuid = uuid.UUID(str(right_job_id))
    except (ValueError, TypeError):
        raise PermanentJobError("left_job_id and right_job_id must be valid UUID")
    
    if left_uuid == right_uuid:
        raise PermanentJobError("left_job_id and right_job_id must be different")
    
    return str(left_uuid), str(right_uuid)

def validate_source_job(job_data: dict, job_id: str, side: str) -> Dict[str, Any]:
    """
    Валидация исходной задачи WORD_STATS
    
    Returns:
        Dict[str, Any]: результат задачи с top_words
    
    Raises:
        PermanentJobError: при ошибках валидации
    """
    if job_data is None:
        raise PermanentJobError(f"{side.capitalize()} source job not found")
    
    if job_data.get("type") != JobType.WORD_STATS.value:
        raise PermanentJobError(f"{side.capitalize()} source job must be of type WORD_STATS")
    
    if job_data.get("status") != JobStatus.DONE.value:
        raise PermanentJobError(f"{side.capitalize()} source job must be completed with status DONE")
    
    result = job_data.get("result")
    if result is None:
        raise PermanentJobError(f"{side.capitalize()} source job result is missing")
    
    try:
        result_dict = json.loads(result) if isinstance(result, str) else result
    except json.JSONDecodeError:
        raise PermanentJobError(f"{side.capitalize()} source job result is not valid JSON")
    
    if not isinstance(result_dict, dict):
        raise PermanentJobError(f"{side.capitalize()} source job result must be a dictionary")
    
    if "top_words" not in result_dict:
        raise PermanentJobError(f"{side.capitalize()} source job result must contain top_words field")
    
    if not isinstance(result_dict["top_words"], dict):
        raise PermanentJobError(f"{side.capitalize()} source job top_words must be a dictionary")
    
    return result_dict

def compare_word_stats(left_result: dict, right_result: dict) -> dict:
    """
    Сравнение результатов двух задач WORD_STATS
    
    Args:
        left_result: результат первой задачи
        right_result: результат второй задачи
    
    Returns:
        dict: словарь с результатами сравнения
    """
    left_top_words = set(left_result["top_words"].keys())
    right_top_words = set(right_result["top_words"].keys())
    
    common_words = sorted(list(left_top_words & right_top_words))
    left_only = sorted(list(left_top_words - right_top_words))
    right_only = sorted(list(right_top_words - left_top_words))
    
    return {
        "common_words": common_words,
        "left_only": left_only,
        "right_only": right_only
    }

async def process_word_stats_compare(
    job_id: str,
    payload: dict,
    job_repository: JobRepository
) -> dict:
    """
    Основная функция обработки задачи WORD_STATS_COMPARE
    """
    # 1. Валидация payload
    left_job_id, right_job_id = validate_payload(payload)
    
    # 2. Выгрузка задач из БД
    left_job = await job_repository.get_by_id(left_job_id)
    right_job = await job_repository.get_by_id(right_job_id)
    
    # 3. Валидация левой задачи
    left_result_dict = validate_source_job(left_job, left_job_id, "left")
    
    # 4. Валидация правой задачи
    right_result_dict = validate_source_job(right_job, right_job_id, "right")
    
    # 5. Сравнение слов
    comparison_result = compare_word_stats(left_result_dict, right_result_dict)
    
    # 6. Формирование результата
    result = {
        "left_job_id": left_job_id,
        "right_job_id": right_job_id,
        "left_url": left_result_dict.get("url", ""),
        "right_url": right_result_dict.get("url", ""),
        **comparison_result
    }
    
    return result