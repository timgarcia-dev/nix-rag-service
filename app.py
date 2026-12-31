import os
from pathlib import Path

import chromadb
import ollama
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
CHAT_MODEL = os.getenv("CHAT_MODEL", "llama3.2:3b")
DB_PATH = os.getenv("DB_PATH", "./chroma_db")

app = FastAPI(
    title="Nix Local RAG Service",
    description="Reproducible FastAPI service for indexing Markdown/text notes and querying via local Ollama.",
    version="0.1.0",
)

def get_collection():
    client = chromadb.PersistentClient(path=DB_PATH)
    return client.get_or_create_collection(name="notes")

def chunk_text(text: str, size: int = 800, overlap: int = 100) -> list[str]:
    if size <= overlap:
        raise ValueError("Chunk size must be greater than overlap")
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + size])
        start += size - overlap
    return chunks

class IndexRequest(BaseModel):
    folder: str = Field(..., description="Directory path containing .md or .txt files")

class IndexResponse(BaseModel):
    files_indexed: int
    chunks_indexed: int

class AskRequest(BaseModel):
    question: str = Field(..., min_length=2, description="Question to ask against indexed notes")
    top_k: int = Field(default=3, ge=1, le=10)

class AskResponse(BaseModel):
    answer: str
    sources: list[str]

@app.get("/health")
def health_check():
    return {"status": "ok", "chat_model": CHAT_MODEL, "embed_model": EMBED_MODEL}

@app.post("/index", response_model=IndexResponse)
def index_documents(req: IndexRequest):
    target = Path(req.folder)
    if not target.exists() or not target.is_dir():
        raise HTTPException(status_code=404, detail=f"Directory not found: {req.folder}")

    files = list(target.rglob("*.md")) + list(target.rglob("*.txt"))
    if not files:
        return IndexResponse(files_indexed=0, chunks_indexed=0)

    collection = get_collection()
    chunk_count = 0

    for file_path in files:
        content = file_path.read_text(encoding="utf-8", errors="ignore").strip()
        if not content:
            continue
        for i, chunk in enumerate(chunk_text(content)):
            emb = ollama.embed(model=EMBED_MODEL, input=chunk)["embeddings"][0]
            collection.upsert(
                ids=[f"{file_path}:{i}"],
                embeddings=[emb],
                documents=[chunk],
                metadatas=[{"source": str(file_path)}],
            )
            chunk_count += 1

    return IndexResponse(files_indexed=len(files), chunks_indexed=chunk_count)

@app.post("/ask", response_model=AskResponse)
def ask_question(req: AskRequest):
    collection = get_collection()
    q_emb = ollama.embed(model=EMBED_MODEL, input=req.question)["embeddings"][0]
    results = collection.query(query_embeddings=[q_emb], n_results=req.top_k)

    docs = results["documents"][0] if results.get("documents") else []
    sources = sorted({m["source"] for m in results["metadatas"][0]}) if results.get("metadatas") else []

    if not docs:
        raise HTTPException(status_code=404, detail="No indexed notes found. Call POST /index first.")

    context = "\n\n---\n\n".join(docs)
    prompt = (
        "Answer the question concisely using ONLY the context below.\n\n"
        f"Context:\n{context}\n\nQuestion: {req.question}"
    )

    response = ollama.chat(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    return AskResponse(answer=response["message"]["content"].strip(), sources=sources)
