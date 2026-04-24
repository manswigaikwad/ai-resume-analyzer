from fastapi import APIRouter, File, HTTPException, UploadFile

from services.resume_ingest import ingest_resume

router = APIRouter(prefix="", tags=["resume"])


@router.post("/upload")
async def upload_resume(file: UploadFile = File(...)) -> dict:
    try:
        result = await ingest_resume(file)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to ingest resume")
