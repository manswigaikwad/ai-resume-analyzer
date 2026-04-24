import logging
import os
from typing import List, Tuple

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from utils.file_utils import ensure_dir
from utils.settings import settings
from services.llm_provider import get_embeddings

logger = logging.getLogger(__name__)


def _resume_index_dir(resume_id: str) -> str:
    return os.path.join(settings.faiss_indexes_root_dir, resume_id)


def resume_index_exists(resume_id: str) -> bool:
    return os.path.isdir(_resume_index_dir(resume_id))


def _load_vectorstore(index_dir: str) -> FAISS | None:
    if not os.path.isdir(index_dir):
        return None
    try:
        embeddings = get_embeddings()
        return FAISS.load_local(index_dir, embeddings, allow_dangerous_deserialization=True)
    except Exception:
        logger.exception("Failed to load FAISS index from %s", index_dir)
        return None


def get_or_create_vectorstore_for_resume(resume_id: str) -> FAISS:
    ensure_dir(settings.faiss_indexes_root_dir)
    index_dir = _resume_index_dir(resume_id)

    existing = _load_vectorstore(index_dir)
    if existing is not None:
        return existing

    ensure_dir(index_dir)
    embeddings = get_embeddings()
    vs = FAISS.from_documents([Document(page_content="init", metadata={"type": "init"})], embeddings)
    vs.delete([0])
    vs.save_local(index_dir)
    return vs


def add_documents_for_resume(resume_id: str, docs: List[Document]) -> Tuple[int, int]:
    if not docs:
        return (0, 0)

    vs = get_or_create_vectorstore_for_resume(resume_id)
    before = len(vs.index_to_docstore_id)
    vs.add_documents(docs)
    vs.save_local(_resume_index_dir(resume_id))
    after = len(vs.index_to_docstore_id)
    return (before, after)
