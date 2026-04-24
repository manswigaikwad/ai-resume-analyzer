import io
from typing import List

import docx2txt
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader

from utils.file_utils import clean_text


def load_pdf(path: str) -> List[Document]:
    loader = PyPDFLoader(path)
    docs = loader.load()
    for d in docs:
        d.page_content = clean_text(d.page_content)
    return [d for d in docs if d.page_content]


def load_docx_bytes(file_bytes: bytes, source_name: str) -> List[Document]:
    with io.BytesIO(file_bytes) as f:
        text = docx2txt.process(f)
    text = clean_text(text or "")
    if not text:
        return []
    return [Document(page_content=text, metadata={"source": source_name})]
