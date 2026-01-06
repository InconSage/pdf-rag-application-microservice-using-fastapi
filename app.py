import uvicorn
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from database.db import Base,engine
from routes.rag import rag_router
from models.rag_doc import Corpus

# ==========================================================
# 🚀 Initialize FastAPI App
# ==========================================================
app = FastAPI(title="RAG API", version="1.0.0")#!docs_url=None, redoc_url=None, openapi_url=None

# ==========================================================
# 🌐 CORS Middleware
# ==========================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # Allow all origins (adjust for production)
    allow_credentials=True,
    allow_methods=["*"],        # Allow all methods
    allow_headers=["*"],        # Allow all headers
)


app.include_router(rag_router, prefix="/api/v1")

Base.metadata.create_all(engine)

# ==========================================================
# ▶️ Entry Point
# ==========================================================

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)