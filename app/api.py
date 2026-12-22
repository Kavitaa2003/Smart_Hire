"""Single-user localhost interview API and static browser interface."""
import io,os
from pathlib import Path
from typing import Literal
from fastapi import FastAPI,File,UploadFile,HTTPException,Request
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from urllib.parse import urlsplit
from pypdf import PdfReader
from dotenv import load_dotenv
from app.bank import TOPICS,select_topics
from app.store import SessionStore

ROOT=Path(__file__).resolve().parents[1]
load_dotenv(ROOT/".env")
class StartRequest(BaseModel):
    topics:list[str]=Field(min_length=1,max_length=8)
    question_limit:int=Field(default=8,ge=1,le=32)
class AnswerRequest(BaseModel):
    question_id:str=Field(min_length=1,max_length=20)
    answer:str=Field(min_length=1,max_length=5000)
    use_llm:bool=False

def create_app(store=None):
    store=store or SessionStore(Path(os.getenv("HIRING_DB",ROOT/"local_data/smarthire.sqlite3")))
    app=FastAPI(title="SmartHire — Local Interview Practice",version="2.0")
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1","testserver"])
    @app.middleware("http")
    async def local_changes(request:Request,call_next):
        origin=request.headers.get("origin")
        if request.method in {"POST","DELETE"} and (request.headers.get("sec-fetch-site")=="cross-site" or (origin and urlsplit(origin).netloc!=request.headers.get("host"))):
            return JSONResponse({"detail":"Cross-origin changes blocked."},status_code=403)
        response=await call_next(request);response.headers["Cache-Control"]="no-store";return response
    @app.exception_handler(ValueError)
    async def invalid(_,exc):return JSONResponse({"detail":str(exc)},status_code=422)
    @app.exception_handler(KeyError)
    async def missing(_,exc):return JSONResponse({"detail":"Session not found."},status_code=404)
    @app.get("/")
    def index():return FileResponse(ROOT/"app/static/index.html")
    app.mount("/static",StaticFiles(directory=ROOT/"app/static"),name="static")
    @app.get("/health")
    def health():return {"ok":True}
    @app.get("/topics")
    def topics():return list(TOPICS)
    @app.post("/profile")
    def profile(file:UploadFile=File(...)):
        data=file.file.read(5*1024*1024+1);file.file.close()
        if len(data)>5*1024*1024:raise HTTPException(413,"Resume exceeds 5 MB.")
        suff=Path(file.filename or "").suffix.lower()
        try:
            if suff==".pdf":
                reader=PdfReader(io.BytesIO(data))
                if len(reader.pages)>20:raise ValueError("Resume exceeds 20 pages.")
                extracted=" ".join(p.extract_text() or "" for p in reader.pages)
            elif suff==".txt":extracted=data.decode("utf-8-sig")
            else:raise ValueError("Upload TXT or text-based PDF.")
        except Exception as exc:raise HTTPException(422,"Unable to read resume. Use a text PDF or TXT.") from exc
        if not extracted.strip():raise ValueError("No readable text. Use a text PDF or TXT.")
        # Only topic suggestions are returned; resume bytes and full text are not persisted.
        return {"topics":select_topics(extracted[:50000])}
    @app.post("/sessions",status_code=201)
    def start(body:StartRequest):
        if any(x not in TOPICS for x in body.topics):raise ValueError("Unknown topic.")
        return store.create(list(dict.fromkeys(body.topics)),body.question_limit)
    @app.get("/sessions/{id}")
    def get(id:str):return store.view(id)
    @app.post("/sessions/{id}/answer")
    def answer(id:str,body:AnswerRequest):return store.answer(id,body.question_id,body.answer,body.use_llm)
    @app.get("/sessions/{id}/report")
    def report(id:str):return store.report(id)
    @app.delete("/sessions/{id}")
    def delete(id:str):store.delete(id);return {"ok":True}
    return app

app=create_app()
