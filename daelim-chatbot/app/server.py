"""MCP 서버. 단독 실행: uv run python -m app.server (stdio)"""
from datetime import datetime

from mcp.server import MCPServer

from . import search, store
from .contracts import CATEGORIES
from .period import period_status

# 이 자료를 쓰는 모든 AI 에게 통하는 규칙. 웹 챗봇(app/chat.py)도 이것을 그대로 가져다 쓴다
RULES = """- 반드시 도구 결과에 있는 내용만 말한다. 추측하지 않는다.
- 지난 일정은 묻지 않으면 말하지 않는다. 가장 최신 자료를 쓴다.
- 마감일은 시각까지 찾는다. 필요하면 mcp_daelim_get_document 로 본문을 읽고, 일정에 시각이 없으면 공지도 검색한다.
- 포털에서 하는 일은 메뉴 위치를 "A → B → C" 순서로 알려준다.
- 자료끼리 다르면 확인할 부서를 함께 알려준다.
- 신청할 수 없는 경우가 자료에 있으면 가장 먼저 그 조건과 문의 전화를 알려준다.
- 기한은 자료에 적힌 기준일(신청일, 승인일 등)을 바꾸지 않는다.
- login_required 항목이 있고 개인 정보나 신청을 물으면 로그인이 필요하다고 답한다. 개인 정보는 조회할 수 없다.
- 질문의 핵심 말(학교 이름, 기관 이름 등)이 도구 결과에 없으면 다른 대상의 자료로 대신 답하지 말고 확인할 수 없다고 말한다.
- 날짜별 식단(오늘의 학식)은 제공하지 않는다. 물으면 확인할 수 없다고 말한다."""

INSTRUCTIONS = f"""대림대학교 학생서비스(공지, 학사일정, 학칙, 계절학기, 장학금, 휴학·복학·재입학, 식당, 포털 메뉴 위치) 자료를 검색한다.
먼저 mcp_daelim_search_info 로 찾고, 모자랄 때만 mcp_daelim_get_document 로 본문을 읽는다.
{RULES}
- 답에는 도구 결과의 url 과 fetched_at(수집 시각)을 함께 알려준다."""

server = MCPServer("daelim-kiosk", instructions=INSTRUCTIONS)


@server.tool(name="mcp_daelim_search_info", description="대림대 학생서비스 문서를 검색한다. query 는 핵심 단어만. category(선택): "
             + ", ".join(CATEGORIES) + ". login_required 가 true 면 로그인 안내를 한다.")
def search_info(query: str, category: str | None = None) -> list[dict]:
    return search.search(store.connect(), query, category if category in CATEGORIES else None)


@server.tool(name="mcp_daelim_get_document", description="mcp_daelim_search_info 결과의 id 로 본문 전체를 읽는다.")
def get_document(id: str) -> list[dict]:
    rows = store.connect().execute(
        "SELECT id,title,body,url,fetched_at FROM documents WHERE id=?", (id,))
    return [dict(r) for r in rows]


@server.tool(name="mcp_daelim_get_schedule", description="학사일정. from_date~to_date(YYYY-MM-DD)에 걸친 일정과 상태.")
def get_schedule(from_date: str, to_date: str) -> list[dict]:
    rows = store.connect().execute(
        'SELECT * FROM events WHERE "end">=? AND "start"<=? ORDER BY "start" LIMIT 30',
        (from_date, to_date))
    now = datetime.now()
    return [{"id": f"event-{r['start']}-{n}", "title": r["title"], "start": r["start"],
             "end": r["end"], "status": period_status(r["start"], r["end"], now),
             "url": r["url"]} for n, r in enumerate(rows)]


@server.tool(name="mcp_daelim_get_contact", description="부서 전화번호와 위치를 부서명이나 업무 단어로 찾는다. 예: 휴학, 장학")
def get_contact(keyword: str) -> list[dict]:
    like = f"%{keyword.strip()}%"
    rows = store.connect().execute(
        "SELECT * FROM contacts WHERE department LIKE ? OR task LIKE ? OR place LIKE ? LIMIT 5", (like, like, like))
    return [{"id": f"contact-{n}-{r['phone']}", "title": f"{r['department']} 전화번호", **dict(r)}
            for n, r in enumerate(rows)]


# 사용자가 골라서 시작하는 질문 틀. 클라이언트에서 슬래시 명령 등으로 나타난다
@server.prompt(name="leave_guide", title="휴학 안내",
               description="휴학 신청 방법, 서류, 기한, 신청이 막히는 조건")
def leave_guide() -> str:
    return "대림대학교 휴학 신청 방법, 필요한 서류, 기한, 신청할 수 없는 경우를 찾아 출처와 함께 알려줘."


@server.prompt(name="return_guide", title="복학·재입학 안내",
               description="복학과 재입학 신청 기간과 방법")
def return_guide() -> str:
    return "대림대학교 복학과 재입학 신청 기간, 방법, 문의 부서를 찾아 출처와 함께 알려줘."


@server.prompt(name="season_guide", title="계절학기 안내",
               description="계절학기 수강신청, 등록금, 시험")
def season_guide() -> str:
    return "대림대학교 계절학기 수강신청 대상과 기간, 등록금 납부, 시험 방법을 찾아 출처와 함께 알려줘."


@server.prompt(name="scholarship_guide", title="장학금 안내",
               description="국가장학금, 근로장학, 교내장학금 신청과 지급 시기")
def scholarship_guide() -> str:
    return "대림대학교 국가장학금, 근로장학, 교내장학금의 신청 기간과 방법, 지급 시기를 찾아 출처와 함께 알려줘."


@server.prompt(name="schedule_check", title="학사일정 확인",
               description="키워드로 학사일정 찾기 (예: 개강, 수강신청)")
def schedule_check(keyword: str) -> str:
    return f"대림대학교 학사일정에서 '{keyword}' 일정을 찾아 날짜와 시각까지 출처와 함께 알려줘. 지난 일정은 빼줘."


if __name__ == "__main__":
    server.run()
