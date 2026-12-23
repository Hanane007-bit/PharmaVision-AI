"""
PharmaVision-AI - FastAPI Backend

NLP-focused medical packaging text analyzer.
"""

import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(dotenv_path=env_path)
except ImportError:
    # python-dotenv not installed, manually load .env file
    env_path = Path(__file__).parent / '.env'
    if env_path.exists():
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()


def validate_production_settings() -> None:
    """Fail fast instead of starting a public API with demonstration secrets."""
    if os.getenv("APP_ENV", "development").lower() not in {"production", "prod"}:
        return

    required = ("DATABASE_URL", "AUTH_SECRET_KEY", "CORS_ORIGINS")
    missing = [name for name in required if not os.getenv(name, "").strip()]
    if missing:
        raise RuntimeError(f"Missing production configuration: {', '.join(missing)}")

    value = os.environ["AUTH_SECRET_KEY"]
    if len(value) < 32 or value.lower().startswith(("change", "example", "votre")):
        raise RuntimeError("AUTH_SECRET_KEY must be a random secret of at least 32 characters in production")

    origins = [origin.strip() for origin in os.environ["CORS_ORIGINS"].split(",") if origin.strip()]
    if not origins or "*" in origins or any(not origin.startswith("https://") for origin in origins):
        raise RuntimeError("CORS_ORIGINS must contain only explicit HTTPS origins in production")


validate_production_settings()

from api.routes import router as api_router
from database import initialize_database

# Create FastAPI app
app = FastAPI(
    title="PharmaVision-AI",
    description="""
    NLP-focused medical packaging text analyzer.
    
    ## Features
    
    - **Text Preprocessing**: Clean and normalize OCR text
    - **Entity Extraction**: Extract drug names, dosages, warnings, etc.
    - **Section Classification**: Identify posologie, indications, contraindications
    - **Dosage Parsing**: Understand frequency, quantity, and age-based dosing
    - **Warning Detection**: Classify warnings by severity
    - **LLM Analysis**: Semantic understanding and summarization (optional)
    
    ## Endpoints
    
    - `POST /analyze` - Analyze medical packaging text
    - `GET /samples` - Get sample texts for testing
    - `GET /health` - Health check
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]

# Configure CORS. Set CORS_ORIGINS to the deployed frontend domain(s).
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router, prefix="/api")

# Prometheus scrapes this endpoint; it is deliberately outside the API prefix.
Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)


@app.on_event("startup")
def startup() -> None:
    """Ensure PostgreSQL schema exists and import the initial catalogue once."""
    initialize_database()


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "PharmaVision-AI",
        "version": "1.0.0",
        "description": "NLP-focused medical packaging text analyzer",
        "documentation": "/docs",
        "endpoints": {
            "analyze": "/api/analyze",
            "samples": "/api/samples",
            "health": "/api/health",
        },
        "features": [
            "Text preprocessing and OCR error correction",
            "Medical entity extraction (NER)",
            "Section classification",
            "Dosage instruction parsing",
            "Warning detection with severity levels",
            "LLM-powered semantic analysis",
            "Structured JSON output with confidence scores",
        ]
    }


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=True,
    )
