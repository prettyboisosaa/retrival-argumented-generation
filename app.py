from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from rag_core import ask, chunk_count

app = FastAPI()


class Question(BaseModel):
    question: str


@app.get("/")
def home():
    return FileResponse("static/index.html")


@app.get("/stats")
def stats():
    return {"chunks": chunk_count()}


@app.post("/ask")
def ask_endpoint(payload: Question):
    return ask(payload.question)
