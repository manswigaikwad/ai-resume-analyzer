from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    resume_id: str | None = Field(default=None, min_length=8, max_length=64)
    question: str = Field(..., min_length=3, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)


class SectionScores(BaseModel):
    skills_match: int = Field(..., ge=0, le=100)
    experience_quality: int = Field(..., ge=0, le=100)
    ats_optimization: int = Field(..., ge=0, le=100)


class ResumeAnalysisResponse(BaseModel):
    score: int = Field(..., ge=0, le=100)
    strengths: list[str]
    weaknesses: list[str]
    suggestions: list[str]
    section_scores: SectionScores
    missing_skills: list[str]
    job_fit_summary: str
