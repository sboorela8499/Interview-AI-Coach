import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import health, interviews, library, topics
from app.auth import routes as auth
from app.core.config import get_settings
from app.core.errors import register_handlers
from app.negotiation import routes as negotiation
from app.resume import routes as resume

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="AI Interview Coach API")
settings = get_settings()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-Client-Id", "Authorization"],
)
register_handlers(app)

if settings.auth_enabled and len(settings.session_secret) < 32:
    raise RuntimeError("Sign-in needs SESSION_SECRET with at least 32 characters.")

app.include_router(health.router)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(topics.router, prefix="/api/v1")
app.include_router(interviews.router, prefix="/api/v1")
app.include_router(library.router, prefix="/api/v1")
app.include_router(resume.router, prefix="/api/v1")
app.include_router(negotiation.router, prefix="/api/v1")
