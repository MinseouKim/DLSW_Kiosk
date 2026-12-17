import asyncio
from datetime import datetime

from types import SimpleNamespace as NS

import anthropic
import httpx2
import pytest

from app import search, store, web
from app.chat import NOT_FOUND, ask, parse_answer
from app.contracts import Document


def make_db():
    con = store.connect(":memory:")
    store.replace(con, [Document("p-0", "page780", "leave", "휴학", "휴학은 학생포털에서 신청",
                                 "https://example.test/leave")])
    return con


def test_two_letter_words_and_no_evidence():
    con = make_db()
    assert search.search(con, "휴학은 어떻게 해?")[0]["id"] == "p-0"
    assert search.search(con, "우주선 주차권 발급") == []
    assert search.search(con, "내 성적 알려줘")[0]["login_required"]


def test_answer_without_real_source_is_refused():
    text = '{"found": true, "summary": "됩니다", "source_ids": ["지어낸-id"]}'
    assert parse_answer(text, {}, datetime.now())["summary"] == NOT_FOUND


def api_error(code):
    response = httpx2.Response(code, request=httpx2.Request("POST", "https://example.test"))
    return anthropic.APIStatusError("x", response=response, body=None)


def test_tool_loop_through_mcp(monkeypatch):
    monkeypatch.setattr(store, "connect", lambda path=None, con=make_db(): con)

    def reply(block):
        return NS(content=[block], usage=NS(input_tokens=100))

    replies = [
        reply(NS(type="tool_use", id="t1", name="mcp_daelim_search_info", input={"query": "휴학"})),
        reply(NS(type="text", text='{"found": true, "summary": "포털에서 신청해요.", "source_ids": ["p-0"]}'))]

    class Messages:
        async def create(self, **kwargs):
            return replies.pop(0)

        async def count_tokens(self, **kwargs):
            return NS(input_tokens=900)

    got = asyncio.run(ask("휴학 어떻게 해?", client=NS(messages=Messages())))
    assert got["sources"][0]["url"] == "https://example.test/leave"
    assert got["tokens"] == {"used": 200, "full": 900}


def test_api_error_is_not_wrapped(monkeypatch):
    monkeypatch.setattr(store, "connect", lambda path=None, con=make_db(): con)

    class Messages:
        async def create(self, **kwargs):
            raise api_error(429)

    with pytest.raises(anthropic.APIStatusError) as raised:
        asyncio.run(ask("휴학", client=NS(messages=Messages())))
    assert raised.value.status_code == 429


@pytest.mark.parametrize("code", [429, 503])
def test_api_failure_falls_back_to_search(monkeypatch, code):
    monkeypatch.setattr(store, "connect", lambda path=None, con=make_db(): con)
    monkeypatch.setenv("FACTCHAT_API_KEY", "test")

    async def fail(question):
        raise api_error(code)

    monkeypatch.setattr(web, "ask", fail)
    got = asyncio.run(web.chat(web.Question(question="휴학")))
    assert "검색 결과만" in got["summary"]
    assert got["sources"][0]["url"] == "https://example.test/leave"


def test_server_shares_rules_with_chat_and_offers_prompts():
    import asyncio
    from mcp import Client
    from app.chat import PROMPT
    from app.server import INSTRUCTIONS, RULES, server

    assert RULES in PROMPT and RULES in INSTRUCTIONS
    assert "{today}" in PROMPT and "url" in INSTRUCTIONS

    async def names():
        async with Client(server) as c:
            prompts = (await c.list_prompts()).prompts
            text = (await c.get_prompt("schedule_check", {"keyword": "개강"})).messages[0].content.text
            return [p.name for p in prompts], text

    listed, text = asyncio.run(names())
    assert listed == ["leave_guide", "return_guide", "season_guide", "scholarship_guide", "schedule_check"]
    assert "개강" in text


def test_tidy_contact():
    from app.chat import tidy_contact
    assert tidy_contact("확인 가능한 부서 전화번호 없음") == ""
    assert tidy_contact("교무·인사팀 0314674713") == "교무·인사팀 031-467-4713"
    assert tidy_contact("학생복지팀 031-467-4722") == "학생복지팀 031-467-4722"


def test_off_topic_gets_school_life_prompt():
    from datetime import datetime
    from app.chat import OFF_TOPIC, NOT_FOUND, parse_answer
    now = datetime(2026, 12, 17)
    assert parse_answer('{"found": false, "school_related": false}', {}, now)["summary"] == OFF_TOPIC
    assert parse_answer('{"found": false}', {}, now)["summary"] == NOT_FOUND
    assert "학교생활" in OFF_TOPIC


def test_phone_numbers_in_text_are_removed_and_not_found_keeps_contact():
    """본문에 모델이 쓴 번호는 지우고(번호는 연락처 칸만), 못 찾은 답에도 표에서 고른 연락처는 남긴다."""
    from datetime import datetime
    from app.chat import NOT_FOUND, parse_answer, without_phone
    assert without_phone("교육행정팀(031-467-4713)에 제출한다") == "교육행정팀에 제출한다"
    assert without_phone("2026 2027학년도, 2027-01-11~01-22, 80,000원") == "2026 2027학년도, 2027-01-11~01-22, 80,000원"
    sources = {"d1": {"title": "t", "url": "u"}}
    answer = parse_answer('{"found": true, "summary": "031-467-4714 로 문의", "steps": ["a(031-467-4713)"], "source_ids": ["d1"], "contact_ids": ["c1"]}',
                          sources, datetime(2026, 12, 17), {"c1": "교육행정팀 031-467-4714"})
    assert "031" not in answer["summary"] + "".join(answer["steps"]) and answer["contact"] == "교육행정팀 031-467-4714"
    missing = parse_answer('{"found": false, "contact_ids": ["c1"]}', {}, datetime(2026, 12, 17), {"c1": "교육행정팀 031-467-4714"})
    assert missing["summary"] == NOT_FOUND and missing["contact"] == "교육행정팀 031-467-4714"
