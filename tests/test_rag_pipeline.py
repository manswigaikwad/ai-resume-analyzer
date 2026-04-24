import types

import pytest
from langchain_core.documents import Document

from rag_pipeline.schemas import AskRequest, ResumeAnalysisResponse
import rag_pipeline.rag as rag


class _FakeLLMResponse:
    def __init__(self, content: str):
        self.content = content


class _FakeLLM:
    def __init__(self, content: str):
        self._content = content

    def invoke(self, _messages):
        return _FakeLLMResponse(self._content)


class _FakeRetriever:
    def __init__(self, docs):
        self._docs = docs

    def get_relevant_documents(self, _question):
        return self._docs


class _FakeVS:
    def __init__(self, docs):
        self._docs = docs

    def as_retriever(self, search_kwargs=None):
        return _FakeRetriever(self._docs)


@pytest.mark.asyncio
async def test_answer_question_validates_schema(monkeypatch):
    monkeypatch.setattr(rag, "resume_index_exists", lambda _rid: True)
    monkeypatch.setattr(rag, "get_latest_resume_id", lambda: "rid12345678")
    monkeypatch.setattr(rag, "get_or_create_vectorstore_for_resume", lambda _rid: _FakeVS([Document(page_content="Python, FastAPI", metadata={})]))

    llm_json = {
        "score": 78,
        "strengths": ["Clear tech stack"],
        "weaknesses": ["Missing metrics"],
        "suggestions": ["Add quantified impact"],
        "section_scores": {"skills_match": 80, "experience_quality": 70, "ats_optimization": 75},
        "missing_skills": ["Docker"],
        "job_fit_summary": "Good fit for backend roles."
    }
    monkeypatch.setattr(rag, "get_chat_llm", lambda: _FakeLLM(__import__("json").dumps(llm_json)))

    out = await rag.answer_question(AskRequest(question="Evaluate my resume"))
    validated = ResumeAnalysisResponse.model_validate(out)
    assert validated.score == 78


@pytest.mark.asyncio
async def test_answer_question_requires_resume_when_none_uploaded(monkeypatch):
    monkeypatch.setattr(rag, "get_latest_resume_id", lambda: None)
    with pytest.raises(ValueError) as e:
        await rag.answer_question(AskRequest(question="Any feedback?"))
    assert "resume_id is required" in str(e.value)


@pytest.mark.asyncio
async def test_answer_question_rejects_invalid_json(monkeypatch):
    monkeypatch.setattr(rag, "resume_index_exists", lambda _rid: True)
    monkeypatch.setattr(rag, "get_latest_resume_id", lambda: "rid12345678")
    monkeypatch.setattr(rag, "get_or_create_vectorstore_for_resume", lambda _rid: _FakeVS([Document(page_content="Experience: ...", metadata={})]))
    monkeypatch.setattr(rag, "get_chat_llm", lambda: _FakeLLM("not-json"))

    with pytest.raises(ValueError) as e:
        await rag.answer_question(AskRequest(question="Score it"))
    assert "invalid JSON" in str(e.value)


@pytest.mark.asyncio
async def test_grounding_context_is_in_prompt(monkeypatch):
    monkeypatch.setattr(rag, "resume_index_exists", lambda _rid: True)
    monkeypatch.setattr(rag, "get_latest_resume_id", lambda: "rid12345678")

    docs = [Document(page_content="Skill: Python", metadata={}), Document(page_content="Skill: SQL", metadata={})]
    monkeypatch.setattr(rag, "get_or_create_vectorstore_for_resume", lambda _rid: _FakeVS(docs))

    captured = {"messages": None}

    class _CapturingLLM(_FakeLLM):
        def invoke(self, messages):
            captured["messages"] = messages
            return super().invoke(messages)

    llm_json = {
        "score": 50,
        "strengths": ["Has Python"],
        "weaknesses": ["Missing details"],
        "suggestions": ["Add projects"],
        "section_scores": {"skills_match": 50, "experience_quality": 50, "ats_optimization": 50},
        "missing_skills": [],
        "job_fit_summary": "Partial information."
    }
    monkeypatch.setattr(rag, "get_chat_llm", lambda: _CapturingLLM(__import__("json").dumps(llm_json)))

    await rag.answer_question(AskRequest(question="What skills do I have?"))

    assert captured["messages"] is not None
    joined = "\n".join([getattr(m, "content", "") or "" for m in captured["messages"]])
    assert "Skill: Python" in joined
    assert "Skill: SQL" in joined
