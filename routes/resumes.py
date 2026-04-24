from fastapi import APIRouter

from services.resume_registry import get_latest_resume_id
from services.resume_store import list_resume_ids

router = APIRouter(tags=["resume"])


@router.get("/resumes")
def list_resumes() -> dict:
    return {
        "latest_resume_id": get_latest_resume_id(),
        "resume_ids": list_resume_ids(),
    }
