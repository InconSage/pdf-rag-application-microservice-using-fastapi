from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Depends
)
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from pathlib import Path
import uuid
import shutil
from datetime import datetime

from database.db import get_db
from models.rag_doc import Corpus

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma

from dotenv import load_dotenv
from schemas.rag import RAGQuery
from openai import OpenAI

load_dotenv()
client=OpenAI()
# --------------------------------------------------
# Router
# --------------------------------------------------
rag_router = APIRouter(
    prefix="/rag",
    tags=["RAG"]
)

# --------------------------------------------------
# Media setup
# --------------------------------------------------
MEDIA_DIR = Path("media")
MEDIA_DIR.mkdir(exist_ok=True)

rag_router.mount(
    "/media",
    StaticFiles(directory="media"),
    name="media"
)

# --------------------------------------------------
# Upload & Ingest PDF
# --------------------------------------------------
@rag_router.post("/upload/")
def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # ---------------------------
    # Validate
    # ---------------------------
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # ---------------------------
    # Save file
    # ---------------------------
    stored_name = f"{uuid.uuid4()}.pdf"
    file_path = MEDIA_DIR / stored_name

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # ---------------------------
    # Load PDF
    # ---------------------------
    loader = PyPDFLoader(str(file_path))
    docs = loader.load()

    # ---------------------------
    # Extract FULL TEXT
    # ---------------------------
    full_text = "\n".join(
        doc.page_content for doc in docs if doc.page_content
    )

    if not full_text.strip():
        raise HTTPException(
            status_code=400,
            detail="PDF contains no readable text"
        )

    # ---------------------------
    # Split into chunks
    # ---------------------------
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=400
    )

    chunks = text_splitter.split_documents(docs)

    # ---------------------------
    # Embeddings + Vector Store
    # ---------------------------
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-large"
    )

    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name="learning_rag",
        persist_directory="./chroma_db"
    )

    vector_store.persist()

    # ---------------------------
    # Save metadata + text to DB
    # ---------------------------
    corpus = Corpus(
        document_name=stored_name,
        original_name=file.filename,
        file_path=str(file_path),
        text_content=full_text,
        created_at=datetime.utcnow()
    )

    db.add(corpus)
    db.commit()
    db.refresh(corpus)

    # ---------------------------
    # Response
    # ---------------------------
    return {
        "id": corpus.id,
        "original_name": file.filename,
        "stored_name": stored_name,
        "text_length": len(full_text),
        "chunks": len(chunks),
        "url": f"/media/{stored_name}"
    }



@rag_router.get("/corpus")
def get_all_corpus_docs(
    db: Session = Depends(get_db)
):
    corpus_docs = (
        db.query(Corpus)
        .order_by(Corpus.created_at.desc())
        .all()
    )

    return [
        {
            "id": doc.id,
            "original_name": doc.original_name,
            "stored_name": doc.document_name,
            "file_path": doc.file_path,
            "text_length": len(doc.text_content) if doc.text_content else 0,
            "created_at": doc.created_at,
            "url": f"/media/{doc.document_name}",
        }
        for doc in corpus_docs
    ]


# ---------------------------
# RAG Answer Endpoint
# ---------------------------
@rag_router.post("/answer")
def rag_answer(payload: RAGQuery):
    if not payload.query.strip():
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty"
        )

    # ---------------------------
    # Load Vector Store
    # ---------------------------
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-large"
    )

    vector_store = Chroma(
        collection_name="learning_rag",
        embedding_function=embeddings,
        persist_directory="./chroma_db"
    )

    # ---------------------------
    # Similarity Search
    # ---------------------------
    docs = vector_store.similarity_search(
        payload.query,
        k=payload.k
    )

    if not docs:
        return {
            "query": payload.query,
            "answer": "No relevant context found.",
            "sources": []
        }

    # ---------------------------
    # Build Context
    # ---------------------------
    context_str = "\n\n".join([
        f"""
        Page Content:
        {doc.page_content}

        Page Number: {doc.metadata.get('page', 'N/A')}
        Source: {doc.metadata.get('source', 'N/A')}
        """
                for doc in docs
            ])

    # ---------------------------
    # System Prompt
    # ---------------------------
    system_prompt = f"""
        YOU ARE A HELPFUL AI ASSISTANT.
        ANSWER USING ONLY THE CONTEXT BELOW.
        ALWAYS INCLUDE PAGE NUMBER AND SOURCE.
        IF THE ANSWER IS NOT IN CONTEXT, SAY "I DON'T KNOW".

        CONTEXT:
        {context_str}
        """

    # ---------------------------
    # Chat Completion
    # ---------------------------
    response = client.chat.completions.create(
        model="gpt-5.2",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": payload.query}
        ]
    )

    answer = response.choices[0].message.content

    # ---------------------------
    # Return
    # ---------------------------
    return {
        "query": payload.query,
        "answer": answer,
        "sources": [
            {
                "page": doc.metadata.get("page", "N/A"),
                "source": doc.metadata.get("source", "N/A")
            }
            for doc in docs
        ]
    }