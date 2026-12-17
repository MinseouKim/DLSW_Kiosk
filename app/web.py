"""실행: uv run uvicorn app.web:app  →  http://127.0.0.1:8000"""
import os
from pathlib import Path

import anthropic
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import llms, search, store
from .chat import ask

app = FastAPI()


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=300)


def search_only(question, reason="AI 키가 없어"):
    """AI 를 쓸 수 없을 때: 검색 결과만 보여 준다."""
    hits = search.search(store.connect(), question)
    return {"summary": f"{reason} 검색 결과만 보여드려요." if hits else "확인하지 못했어요.",
            "sources": list({h["url"]: {"title": h["title"], "url": h["url"],
                                        "fetched_at": h["fetched_at"]} for h in hits}.values())}


@app.post("/api/chat")
async def chat(body: Question):
    if not os.environ.get("FACTCHAT_API_KEY"):
        return search_only(body.question)
    try:
        return await ask(body.question)
    except anthropic.APIError as error:  # 한도 초과·혼잡이어도 빈손으로 돌려보내지 않는다
        reason = "지금은 질문이 많아" if getattr(error, "status_code", None) == 429 else "AI 연결에 실패해"
        return search_only(body.question, reason)


def base_of(request: Request):
    return str(request.base_url).rstrip("/")


@app.get("/llms.txt")
def llms_txt(request: Request):
    return PlainTextResponse(llms.index(store.connect(), base_of(request)), media_type="text/plain; charset=utf-8")


@app.get("/llms/quick-reference.md")
def llms_quick_reference(request: Request):
    con = store.connect()
    cards = con.execute("SELECT id,title,body FROM documents WHERE source='card' ORDER BY id").fetchall()
    return PlainTextResponse(llms.quick_reference(base_of(request), cards=cards), media_type="text/markdown; charset=utf-8")


@app.get("/llms/search.md")
def llms_search(request: Request, q: str = ""):
    if not q.strip():
        raise HTTPException(400, "q 에 검색어를 넣어 주세요")
    return PlainTextResponse(llms.search_md(store.connect(), q[:100], base_of(request)), media_type="text/markdown; charset=utf-8")


@app.get("/llms/{name}.md")
def llms_document(name: str):
    text = llms.document_md(store.connect(), name)
    if text is None:
        raise HTTPException(404, "문서를 찾지 못했어요")
    return PlainTextResponse(text, media_type="text/markdown; charset=utf-8")


@app.get("/ai")
def ai_page():
    return FileResponse(Path(__file__).parent / "static" / "ai.html")


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))
