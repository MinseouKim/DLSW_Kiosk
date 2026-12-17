"""학교 FactChat 게이트웨이의 Claude 가 MCP 도구를 골라 부르고, 그 결과만 근거로 답한다."""
import asyncio
import json
import os
import re
from datetime import datetime

import anthropic
from mcp import Client

from . import search, store
from .period import describe_period
from .server import RULES, server

MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")
BASE_URL = os.environ.get("FACTCHAT_BASE_URL", "https://api.baze.co/v1/gateway/claude")
NOT_FOUND = "확인하지 못했어요. 담당 부서에 문의해 주세요."
OFF_TOPIC = "확인하지 못했어요. 저는 대림대학교 학교생활에 관련된 정보를 안내해요. 학교생활에 관련된 정보를 물어봐 주세요."
PROMPT = """너는 대림대학교 학생서비스 안내 챗봇이다. 오늘은 {today} 이다.
""" + RULES + """
- 미리 검색한 결과로 답할 수 있으면 도구를 부르지 않고 바로 답한다. 모자랄 때만 한 번 부른다.
- 쉬운 말로, 한 문장에 한 가지 내용만 40자 안팎으로 쓴다.
- period 는 신청 기간의 날짜가 자료에 적혀 있을 때만 넣는다. 오늘 날짜로 채우지 않는다.
- 신청할 수 없는 조건이 있으면 steps 첫 줄에 쓴다.
- 학생은 규정을 알고 싶은 것이 아니라 무엇을 해야 하는지 알고 싶다. 조문 번호와 원문 문장을 옮기지 말고, 언제·어디서·무엇을·누구에게(전화번호) 순서의 행동으로 풀어 쓴다.
- steps 의 모든 문장은 도구 결과에 있는 내용이어야 한다. 자료에 없는 단계를 보태지 않는다.
- 자료에 없는 부분이 있어도 있는 만큼은 답하고, 없는 것만 짧게 밝힌다. 그때 도구 결과에서 업무가 가장 가까운 부서와 전화번호를 contact 에 쓴다. 전화번호는 업무가 맞는 항목만 쓴다.
- 연락처는 전화번호를 직접 쓰지 말고, 시스템 끝의 [연락처 표]에서 학생이 하려는 일(질문의 의도)에 맞는 업무의 번호표(c12 같은 것)를 contact_ids 에 쓴다. 맞는 업무가 확실하지 않으면 비운다. 전화·위치는 시스템이 붙인다.
- 신청·접수 기간이 자료에 적혀 있고 그 끝이 오늘보다 앞이면, 이미 마감됐다고 summary 첫머리에 쓴다. 다음에 할 수 있는 일(다음 학기 공지 확인, 문의 부서)을 이어서 쓴다.
- 대림대학교 학교생활(수업·학적·장학·시설·행사·취업·증명서 등)과 관련 없는 질문(날씨, 맛집, 일반 상식, 다른 학교, 코딩 숙제 등)이면 도구를 부르지 말고 {{"found": false, "school_related": false}} 만 출력한다. 학교 질문인데 자료에 없으면 school_related 를 쓰지 않는다.
- summary 와 steps 에는 전화번호를 쓰지 않는다. 번호는 contact_ids 로만 알린다. 부서 이름은 써도 된다.
- 자료에 답이 없는 학교 질문(found false)이어도 업무가 가장 가까운 부서의 contact_ids 를 넣는다.
- 학교 이메일·와이파이·포털·도서관·증명서·학생증·시설 같은 학교 서비스 질문은 모두 학교생활 질문이다. 자료에 없어도 school_related 를 false 로 하지 않는다.
- 서로 다른 공고(예: 현장실습과 계절학기)의 기간을 섞지 않는다. 공고 제목에 질문한 대상이 있는 것만 쓴다.
- 신청 기간의 시작이 오늘보다 뒤면 '아직 시작 전'이라고 쓰고 기간을 알려 준다. 끝이 오늘보다 앞일 때만 마감이라고 쓴다.
- 산업체 위탁과정·P-TECH·학사학위·외국인 재직자 표의 학점이나 기간은 질문에 그 말이 없으면 쓰지 않는다.
- 자료에 없는 규정을 있는 것처럼 단정하거나 추측하지 않는다. 대상 조건은 원문의 말 그대로 옮긴다.
- 질문하지 않은 내용(성적 확인 방법, 다른 장학금 등)은 넣지 않는다. 이미 끝난 일정도 넣지 않는다.
- 모집·신청은 [마감] 표시가 없고 기간이 아직 남은 공고만 '지금 가능'으로 안내한다. 공고마다 신청기간·근무기간·장소·전화를 한 줄로 요약한다.
- 질문한 사람의 처지(재학생·휴학생·졸업예정자)와 대상 조건이 다르면 그 차이를 summary 에 쓴다.
마지막 답은 JSON 만 출력한다:
{{"found": true, "summary": "결론 한 문장", "steps": ["최대 4개"],
 "period": {{"start": "YYYY-MM-DD 또는 YYYY-MM-DD HH:MM", "end": "같은 형식"}},
 "contact_ids": ["연락처 표의 번호표 c12 같은 것, 최대 2개"], "source_ids": ["근거로 쓴 도구 결과의 id"]}}
해당 없는 항목은 뺀다. 근거가 없으면 {{"found": false, "contact_ids": ["c12"]}} 만 출력한다."""


def tidy_contact(text):
    """번호가 없는 문장은 비우고, 붙어 있는 번호(0314674713)는 031-467-4713 으로 맞춘다."""
    text = text if isinstance(text, str) else ""
    if not re.search(r"\d{4}", text):
        return ""
    return re.sub(r"\b(0\d{1,2})(\d{3})(\d{4})\b", r"\1-\2-\3", text)


PHONE = re.compile(r"\s*[(（]?\s*(?<![\d.\-])(?:0\d{1,2}-\d{3,4}-\d{4}|\d{3}-\d{4}|0\d{9,10})(?!\d)\s*[)）]?")


def without_phone(text):
    """본문에 모델이 쓴 전화번호는 지운다. 번호는 연락처 칸에서만, 표에 있는 그대로 알린다."""
    return PHONE.sub("", text if isinstance(text, str) else "").strip()


def parse_answer(text, sources, now, contacts=None):
    """모델의 JSON 을 화면용 답으로 바꾼다. 출처 URL 은 도구 결과에서만 가져온다."""
    try:
        raw = json.loads(re.search(r"\{.*\}", text or "", re.S).group(0))
    except (AttributeError, ValueError):
        raw = {}
    if raw.get("school_related") is False:
        return {"summary": OFF_TOPIC, "sources": []}
    used = [sources[i] for i in raw.get("source_ids", []) if i in sources]
    contact = " / ".join(contacts[i] for i in list(raw.get("contact_ids") or [])[:2] if i in (contacts or {}))
    if not raw.get("found") or not raw.get("summary") or not used:
        return {"summary": NOT_FOUND, "sources": [], "contact": contact}
    answer = {"summary": without_phone(raw["summary"]), "steps": [without_phone(x) for x in list(raw.get("steps") or [])[:4]],
              "contact": contact,
              "sources": list({s["url"]: s for s in used}.values())}
    try:
        answer["period"] = describe_period(raw["period"]["start"], raw["period"]["end"], now)
    except (KeyError, TypeError, ValueError):
        pass
    return answer


async def full_tokens(client, con, ids, cache={}):
    """비교 기준: 근거 문서가 속한 분류를 통째로 넣었을 때의 토큰."""
    categories = {r[0] for i in ids for r in
                  con.execute("SELECT category FROM documents WHERE id=?", (i,))}
    async def count(category):
        if category not in cache:
            text = "\n".join(f"{d.title}\n{d.body}" for d in store.documents(con, category))
            result = await client.messages.count_tokens(
                model=MODEL, messages=[{"role": "user", "content": text}])
            cache[category] = result.input_tokens
        return cache[category]

    try:  # 분류가 여럿이어도 동시에 센다
        total = sum(await asyncio.gather(*(count(c) for c in categories)))
    except anthropic.APIError:  # 게이트웨이가 토큰 세기를 지원하지 않으면 비교만 뺀다
        return None
    return total or None


async def ask(question, client=None):
    try:
        return await _ask(question, client or anthropic.AsyncAnthropic(
            api_key=os.environ["FACTCHAT_API_KEY"], base_url=BASE_URL, timeout=60))
    except BaseExceptionGroup as group:  # MCP 연결 안에서 난 오류는 묶여서 나온다
        error = group
        while isinstance(error, BaseExceptionGroup):
            error = error.exceptions[0]
        raise error


async def _ask(question, client):
    now = datetime.now()
    sources, seen_ids, used_tokens = {}, [], 0
    contact_text, contact_lookup = store.contact_table(store.connect())
    async with Client(server) as mcp:

        async def run(name, args):
            result = await mcp.call_tool(name, args)
            rows = (result.structured_content or {}).get("result", [])
            for row in rows:
                sources.setdefault(row["id"], {"title": row["title"], "url": row["url"],
                                               "fetched_at": row.get("fetched_at", "")})
                seen_ids.append(row["id"])
            return rows

        # 검색은 AI 에게 묻지 않고 먼저 한다. 왕복 한 번과 그만큼의 토큰이 준다
        hits = await run("mcp_daelim_search_info", {"query": question})
        bodies = []
        for hit in [h for h in hits if not h["login_required"] and not h["id"].startswith(("event-", "contact-"))][:2]:
            bodies += await run("mcp_daelim_get_document", {"id": hit["id"]})
        found = json.dumps({"search": hits, "documents": bodies}, ensure_ascii=False)

        tools = [{"name": t.name, "description": t.description, "input_schema": t.input_schema}
                 for t in (await mcp.list_tools()).tools]
        messages = [{"role": "user", "content": f"질문: {question}\n\n[미리 검색한 결과]\n{found}"}]
        text = ""
        for turn in range(3):
            response = await client.messages.create(
                model=MODEL, max_tokens=2000, system=PROMPT.format(today=f"{now:%Y-%m-%d %H:%M}") + "\n\n[연락처 표] 번호표 부서 | 업무\n" + contact_text,
                messages=messages, tools=tools, output_config={"effort": "low"}, thinking={"type": "disabled"},
                tool_choice={"type": "auto" if turn < 2 else "none"})
            used_tokens += response.usage.input_tokens
            calls = [b for b in response.content if b.type == "tool_use"]
            if not calls:
                text = "".join(b.text for b in response.content if b.type == "text")
                break
            messages.append({"role": "assistant", "content": response.content})
            results = []
            for call in calls:
                rows = await run(call.name, dict(call.input))
                results.append({"type": "tool_result", "tool_use_id": call.id,
                                "content": json.dumps(rows, ensure_ascii=False)})
            messages.append({"role": "user", "content": results})
    answer = parse_answer(text, sources, now, contact_lookup)
    if answer["summary"] != OFF_TOPIC and not answer.get("contact"):
        answer["contact"] = search.contact_for(store.connect(), question)
    if not answer.get("contact"):
        answer.pop("contact", None)
    if answer["sources"]:
        baseline = await full_tokens(client, store.connect(), seen_ids)
        if baseline:
            answer["tokens"] = {"used": used_tokens, "full": baseline}
    return answer
