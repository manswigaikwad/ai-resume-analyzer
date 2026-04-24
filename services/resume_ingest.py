import logging
import os
import uuid
from typing import List

from fastapi import UploadFile
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from services.document_loaders import load_docx_bytes, load_pdf
from services.vectorstore_service import add_documents_for_resume
from services.resume_registry import set_latest_resume_id
from utils.file_utils import ensure_dir
from utils.settings import settings

logger = logging.getLogger(__name__)


async def ingest_resume(file: UploadFile) -> dict:
    filename = file.filename or "resume"
    ext = os.path.splitext(filename.lower())[1]
    if ext not in {".pdf", ".docx"}:
        raise ValueError("Only PDF and DOCX files are supported")

    ensure_dir(settings.data_dir)

    resume_id = str(uuid.uuid4())

    if ext == ".pdf":
        dest_path = os.path.join(settings.data_dir, f"{resume_id}.pdf")
        content = await file.read()
        with open(dest_path, "wb") as f:
            f.write(content)
        docs = load_pdf(dest_path)
    else:
        content = await file.read()
        docs = load_docx_bytes(content, source_name=filename)

    if not docs:
        raise ValueError("Could not extract any text from the uploaded resume")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunked: List[Document] = []
    for d in docs:
        d.metadata = {**(d.metadata or {}), "resume_id": resume_id, "filename": filename}
        chunked.extend(splitter.split_documents([d]))

    before, after = add_documents_for_resume(resume_id, chunked)
    set_latest_resume_id(resume_id)
    logger.info("Ingested resume %s: %d chunks (index size %d -> %d)", resume_id, len(chunked), before, after)

    return {
        "resume_id": resume_id,
        "filename": filename,
        "chunks_added": len(chunked),
        "index_size": after,
    }
