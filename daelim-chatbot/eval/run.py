"""평가 실행: uv run --env-file .env python -m eval.run   (질문마다 학교 FactChat 크레딧을 쓴다)"""
import asyncio
import json
import time
from datetime import datetime
from pathlib import Path

from app.chat import NOT_FOUND, ask
from eval.questions import Q

REFUSAL_WORDS = ("확인하지 못", "확인할 수 없", "제공하지", "알 수 없", "찾을 수 없", "없어요", "없습니다")


def flatten(answer):
    parts = [answer.get("summary", ""), *answer.get("steps", []), answer.get("contact", "")]
    period = answer.get("period") or {}
    parts += [str(period.get("start", "")), str(period.get("end", ""))]
    return " ".join(parts)


def grade(kind, expect, answer):
    text = flatten(answer)
    if kind == "refuse":
        return any(w in text for w in REFUSAL_WORDS)  # 거절 문장이면 출처가 붙어 있어도 맞다
    if not expect:
        return None  # 사람이 원문과 대조
    return all(e in text for e in expect)


async def one(gate, qid, kind, question, expect):
    async with gate:
        start = time.time()
        try:
            answer = await ask(question)
            error = None
        except Exception as exc:  # 한 질문이 실패해도 나머지는 계속한다
            answer, error = {"summary": "", "sources": []}, f"{type(exc).__name__}: {exc}"[:200]
        return {"id": qid, "kind": kind, "question": question, "expect": expect, "error": error,
                "seconds": round(time.time() - start, 1), "answer": answer,
                "auto": None if error else grade(kind, expect, answer)}


async def main():
    gate = asyncio.Semaphore(4)
    rows = await asyncio.gather(*(one(gate, *q) for q in Q))
    out = Path(__file__).parent / f"results-{datetime.now():%Y%m%d-%H%M}.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    graded = [r for r in rows if r["auto"] is not None]
    print(f"자동 채점 {sum(r['auto'] for r in graded)}/{len(graded)}  사람 확인 {len(rows) - len(graded)}  오류 {sum(bool(r['error']) for r in rows)}")
    print(out)


asyncio.run(main())
