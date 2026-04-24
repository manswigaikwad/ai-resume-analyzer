import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from utils.logging_config import configure_logging
from utils.rate_limit_middleware import RateLimitMiddleware
from routes.health import router as health_router
from routes.upload import router as upload_router
from routes.ask import router as ask_router
from routes.resumes import router as resumes_router


configure_logging()

app = FastAPI(title="AI Resume Analyzer", version="1.0.0")

app.add_middleware(RateLimitMiddleware)

cors_origins = os.getenv("CORS_ALLOW_ORIGINS", "").strip()
if cors_origins:
    origins = [o.strip() for o in cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"] ,
        allow_headers=["*"],
    )

app.include_router(health_router)
app.include_router(upload_router)
app.include_router(ask_router)
app.include_router(resumes_router)
