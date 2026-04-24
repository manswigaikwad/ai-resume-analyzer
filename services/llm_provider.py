from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.embeddings import HuggingFaceEmbeddings

from utils.settings import settings


def get_chat_llm() -> ChatOpenAI:
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is not set")
    return ChatOpenAI(model=settings.chat_model, api_key=settings.openai_api_key, temperature=0)


def get_embeddings():
    if settings.openai_api_key:
        return OpenAIEmbeddings(model=settings.embedding_model, api_key=settings.openai_api_key)

    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
