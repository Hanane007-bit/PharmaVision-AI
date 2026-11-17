"""
Smart MedCover Assistant - FastAPI Backend

NLP-focused medical packaging text analyzer.
"""

import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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

from api.routes import router as api_router

# Create FastAPI app
app = FastAPI(
    title="Smart MedCover Assistant",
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

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins in development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Smart MedCover Assistant",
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
