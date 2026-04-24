import json
import logging
from cachetools import TTLCache
from langchain_core.prompts import ChatPromptTemplate

from rag_pipeline.prompt import SYSTEM_PROMPT
from rag_pipeline.schemas import AskRequest, ResumeAnalysisResponse
from services.llm_provider import get_chat_llm
from services.vectorstore_service import get_or_create_vectorstore_for_resume, resume_index_exists
from services.resume_registry import get_latest_resume_id
from utils.settings import settings

logger = logging.getLogger(__name__)

_cache = TTLCache(maxsize=settings.cache_maxsize, ttl=settings.cache_ttl_seconds)


def _cache_key(req: AskRequest) -> str:
    rid = (req.resume_id or "").strip().lower()
    return f"rid:{rid}|q:{req.question.strip().lower()}|k:{req.top_k}"


async def answer_question(req: AskRequest) -> dict:
    if not req.question.strip():
        raise ValueError("Question cannot be empty")

    resume_id = req.resume_id
    if not resume_id:
        resume_id = get_latest_resume_id()

    if not resume_id:
        raise ValueError("resume_id is required. Upload a resume first via /upload.")

    if not resume_index_exists(resume_id):
        raise ValueError("Unknown resume_id. Upload that resume again or use the latest resume_id.")

    key = _cache_key(req)
    if key in _cache:
        return _cache[key]

    vs = get_or_create_vectorstore_for_resume(resume_id)
    retriever = vs.as_retriever(search_kwargs={"k": req.top_k})
    docs = retriever.get_relevant_documents(req.question)

    if not docs:
        raise ValueError("No resume content found in the index. Upload a resume first via /upload.")

    context = "\n\n".join(
        [f"[Chunk {i+1}] {d.page_content}" for i, d in enumerate(docs) if d.page_content]
    )

    if not context.strip():
        raise ValueError("Retrieved resume context was empty. Upload a clearer resume file and try again.")

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            (
                "human",
                "Resume context:\n{context}\n\nUser question: {question}\n\n"
                "Respond with STRICT JSON only.",
            ),
        ]
    )

    llm = get_chat_llm()
    msg = prompt.format_messages(context=context, question=req.question)
    resp = llm.invoke(msg)

    raw = (resp.content or "").strip()
    try:
        data = json.loads(raw)
    except Exception:
        logger.exception("Model did not return valid JSON. Raw: %s", raw)
        raise ValueError("LLM returned invalid JSON. Try re-asking with a simpler question.")

    try:
        validated = ResumeAnalysisResponse.model_validate(data)
    except Exception:
        logger.exception("LLM JSON did not match required schema. Raw JSON: %s", data)
        raise ValueError("LLM returned JSON but it did not match the required schema.")

    out = validated.model_dump()
    _cache[key] = out
    return out
