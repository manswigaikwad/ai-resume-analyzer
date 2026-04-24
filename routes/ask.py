from fastapi import APIRouter, HTTPException

from rag_pipeline.schemas import AskRequest
from rag_pipeline.rag import answer_question

router = APIRouter(prefix="", tags=["rag"])


@router.post("/ask")
async def ask(req: AskRequest) -> dict:
    try:
        return await answer_question(req)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to answer question")
