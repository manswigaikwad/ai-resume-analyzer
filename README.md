# AI Resume Analyzer (FastAPI + LangChain + FAISS RAG)

## What you get
- Upload a resume (`.pdf` or `.docx`) via `POST /upload`
- Ask questions via `POST /ask` (RAG: retrieve relevant chunks from FAISS and answer grounded in the resume)
- Health check via `GET /health`

## Project structure
- `main.py` FastAPI entrypoint
- `routes/` API routes
- `services/` loaders, embeddings/LLM provider, vectorstore persistence, ingestion
- `rag_pipeline/` prompt + RAG answering
- `utils/` settings, logging, helpers

## Setup (local)
1. Create and activate a virtualenv
2. Install deps:
   - `pip install -r requirements.txt`
3. Create `.env` from `.env.example` and set `OPENAI_API_KEY`
4. Run:
   - `uvicorn main:app --reload --host 0.0.0.0 --port 8000`

## API usage
### 1) Upload
- `POST /upload` (multipart form-data)
- form field: `file`

The upload response includes `resume_id`. Use it in `/ask` to query a specific resume.

### 2) Ask
- `POST /ask`

Example JSON body:
```json
{
  "resume_id": "<resume_id_from_upload>",
  "question": "How strong is my resume for a backend engineer role?",
  "top_k": 5
}
```

### 3) List resumes
- `GET /resumes`

Returns:
- `latest_resume_id`
- `resume_ids`

If `resume_id` is omitted, the API will use the most recently uploaded resume (if available).

Response is strict JSON:
```json
{
  "score": 78,
  "strengths": ["..."],
  "weaknesses": ["..."],
  "suggestions": ["..."],
  "section_scores": {
    "skills_match": 80,
    "experience_quality": 75,
    "ats_optimization": 70
  },
  "missing_skills": ["..."],
  "job_fit_summary": "..."
}
```

## How the RAG pipeline works
- **Ingestion** (`/upload`)
  - Extract text (PDF via `PyPDFLoader`, DOCX via `docx2txt`)
  - Clean whitespace
  - Chunk using `RecursiveCharacterTextSplitter`
  - Embed chunks and persist to a local FAISS index (`data/faiss_index`)
- **Querying** (`/ask`)
  - Retrieve top-k relevant chunks from FAISS
  - Build a grounded prompt (system prompt forces: *only use context*, strict JSON)
  - Call LLM (OpenAI chat model) with temperature 0
  - Parse JSON and return

## Deployment (Render / Railway)
- Command (typical):
  - `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Set environment variables:
  - `OPENAI_API_KEY`
  - Optional: `CHAT_MODEL`, `EMBEDDING_MODEL`
- Persisted storage:
  - If you want the FAISS index to survive restarts, attach a disk/volume and point `FAISS_INDEX_DIR` to that mounted path.

## CORS (for frontend deployments)
If you host a frontend separately, set:
- `CORS_ALLOW_ORIGINS` to a comma-separated list of allowed origins.

Example:
- `CORS_ALLOW_ORIGINS=https://your-frontend.com,http://localhost:8501`

## Rate limiting (recommended)
The backend applies a simple in-memory rate limit to:
- `POST /ask`
- `POST /upload`

Configure via env:
- `RATE_LIMIT_ENABLED` (true/false)
- `RATE_LIMIT_WINDOW_SECONDS` (default 60)
- `RATE_LIMIT_ASK_MAX_REQUESTS` (default 30)
- `RATE_LIMIT_UPLOAD_MAX_REQUESTS` (default 10)

When limited, the API returns HTTP `429`.

## Notes
- The FAISS index is stored locally at `FAISS_INDEX_DIR`.
- `/ask` results are cached briefly (TTL) to reduce repeated calls.

## Streamlit UI (optional)
1. Start the FastAPI backend first.
2. Run Streamlit:
   - `streamlit run streamlit_app.py`

If your backend is not at `http://localhost:8000`, set:
- `API_BASE_URL` (example: `https://your-service.onrender.com`)

## Docker (optional)
Build:
- `docker build -t ai-resume-analyzer .`

Run:
- `docker run -p 8000:8000 --env-file .env ai-resume-analyzer`
