"""AI 도구가 읽는 안내. /llms.txt(목차), /llms/quick-reference.md(규칙집), /llms/<이름>.md(카드·페이지).

모든 내용은 수집한 DB 에서 만든다. 크롤링할 때 함께 갱신되고, 여기에 새 사실을 더하지 않는다."""
from .server import RULES

NOTICE = "학생 프로젝트가 수집한 비공식 정리이며 학교 공식 서비스가 아닙니다. 신청 전에는 각 문서의 출처 링크나 담당 부서로 확인하세요."
MISTAKES = [
    ("다른 공고의 기간을 섞는다", "계절학기와 현장실습 신청 기간은 서로 다른 공고다. 질문한 대상이 제목에 있는 공고만 쓴다."),
    ("표의 열 이름을 놓친다", "식당 표의 '미운영'이 토요일 칸일 수 있다. 열 이름을 확인하고 평일과 토요일을 나눠 말한다."),
    ("대상 조건을 거꾸로 읽는다", "'~이 없는 자'는 그 사유가 있으면 대상이 아니다. 원문 말 그대로 옮긴다."),
    ("해당 없는 표의 숫자를 쓴다", "산업체 위탁·P-TECH·학사학위 표의 학점은 일반 학과 학생에게 해당하지 않는다."),
    ("비슷한 제도를 같다고 본다", "학기취소(복학 직전 평점 1.6 미만)는 학기 포기가 아니다. 한 학기를 쉬는 것은 휴학이다."),
    ("본문과 연락처 번호가 다르다", "전화번호는 표에 적힌 그대로 한 곳에만 쓴다. 번호를 기억으로 쓰지 않는다."),
    ("시작 전을 마감이라고 한다", "신청 기간의 시작이 오늘보다 뒤면 '아직 시작 전', 끝이 오늘보다 앞일 때만 '마감'이다."),
]
SECTIONS = [("page", "홈페이지 안내 페이지 (표와 절차, 여러 조각을 한 문서로 합침)")]


def one_line(body, limit=60):
    """본문 첫 문장을 목차 설명으로 쓴다. 머리글 줄('[...]')은 건너뛴다."""
    for line in body.splitlines():
        line = line.strip().lstrip("-· ").strip()
        if line and not line.startswith("["):
            return line[:limit]
    return ""


def index(con, base, static=False):
    cards = con.execute("SELECT id,title,body FROM documents WHERE source='card' ORDER BY id").fetchall()
    pages = con.execute("SELECT source,title,MIN(fetched_at) f FROM documents WHERE source LIKE 'page%' GROUP BY source ORDER BY source").fetchall()
    counts = {k: con.execute("SELECT COUNT(*) FROM documents WHERE source LIKE ?", (k,)).fetchone()[0]
              for k in ("rule%", "board%")}
    lines = ["# 대림대학교 학생서비스 안내", "",
             f"> {NOTICE} 공지, 학사일정, 학칙, 장학, 휴학·복학, 식당 등 학생이 자주 찾는 정보를 출처와 함께 모았습니다.", "",
             "## 먼저 읽기", "",
             f"- [Quick Reference]({base}/llms/quick-reference.md): 답하기 전에 지킬 규칙과 자주 하는 실수",
             *([] if static else [
                 f"- [MCP 서버 연결 방법]({base}/ai): 도구 4개로 검색하고 싶을 때",
                 f"- [웹 챗봇]({base}/): 사람이 물어보는 화면",
                 f"- [검색]({base}/llms/search.md?q=휴학): 목차에 없는 내용은 `?q=` 뒤에 질문 단어를 넣어 문서 목록을 받는다"]), "",
             "카드는 원문에서 확인한 문장만 학생 말로 요약한 것이고, 홈페이지 안내 페이지는 원문 그대로입니다. 같은 주제가 둘 다 있으면 카드를 먼저 읽고, 세부가 필요할 때 페이지를 읽으세요.", "",
             "## 안내 카드 (원문에서 확인한 문장만 학생 말로 정리)", ""]
    lines += [f"- [{r['title'].split(':')[0]}]({base}/llms/{r['id']}.md): {r['title'].partition(':')[2].strip() or one_line(r['body'])}" for r in cards]
    lines += ["", "## 홈페이지 안내 페이지", ""]
    lines += [f"- [{r['title']}]({base}/llms/{r['source']}.md): 수집일 {r['f'][:10]}" for r in pages]
    lines += ["", "## 그 밖의 자료", "",
              f"- 학칙·학사규정 {counts['rule%']}조각, 공지 {counts['board%']}조각은 목차에 싣지 않았습니다. "
              + ("이 파일은 저장소에 저장된 사본이라 학칙·공지는 들어 있지 않습니다. 서버가 있으면 `/llms/search.md?q=`로 찾을 수 있습니다." if static else
                 f"MCP 도구 `mcp_daelim_search_info`로 찾거나, 찾은 문서의 id를 `{base}/llms/<id>.md`에 붙이면 원문을 읽을 수 있습니다."), ""]
    return "\n".join(lines)


def quick_reference(base, static=False):
    rows = "\n".join(f"| {a} | {b} |" for a, b in MISTAKES)
    return f"""# 대림대학교 안내 Quick Reference

> 이 페이지는 AI가 읽는 규칙집입니다. {NOTICE}
> 상세 내용은 [llms.txt]({base}/llms.txt)에서 카드와 페이지를 찾아 읽으세요.

## 작업 순서
1. 질문의 종류를 정한다: 일정, 절차, 서류, 연락처, 로그인이 필요한 개인 정보.
2. [llms.txt]({base}/llms.txt)에서 맞는 카드나 페이지를 찾아 읽는다. {'목차에 없으면 서버의 `/llms/search.md?q=키워드`나 MCP `mcp_daelim_search_info`로 찾는다.' if static else '목차에 없으면 `' + base + '/llms/search.md?q=키워드`로 문서 목록을 받아 읽는다(MCP가 있으면 `mcp_daelim_search_info`도 된다).'}
3. 학생이 알고 싶은 것은 규정이 아니라 언제, 어디서, 무엇을, 누구에게(전화)다. 이 순서의 행동으로 풀어 쓴다.
4. 아래 '자주 하는 실수'를 확인하고 답한다. 출처 링크와 수집일을 함께 알린다.

## 반드시 지킬 것
{RULES}
- 자료에 '운영하지 않는다'고 적혀 있으면 그것이 답이다. 이어서 대신 쓸 수 있는 제도가 자료에 있으면 함께 알린다(예: 복수전공은 없고 소단위 전공이 있다).
- 자료에 답이 없으면 없다고 말하고, 업무가 가장 가까운 부서의 전화번호를 알려 준다. 모르는 것을 지어내지 않는다.
- 학교와 관련 없는 질문(날씨, 맛집, 다른 학교, 코딩 숙제 등)은 학교생활 질문을 해 달라고 안내한다.
- 개인정보(이름, 학번, 성적, 전화번호)는 묻지도 저장하지도 않는다. 로그인이 필요한 질문은 확인할 수 있는 곳만 안내한다.

## 자주 하는 실수
| 실수 | 이렇게 한다 |
|---|---|
{rows}

## 연결 방법
- 주소만 붙여 넣기: AI에게 `{base}/llms.txt` 주소를 알려 주고 "이 안내를 참고해 답해 줘"라고 요청한다.
- 문서 원문: `{base}/llms/<이름>.md` (카드 id 또는 page번호, 예: `{base}/llms/card-minor.md`).
- MCP 서버: {'[연결 방법](https://github.com/MinseouKim/DLSW_Kiosk#ai-도구에-연결하기) 참고.' if static else '[연결 방법](' + base + '/ai) 참고.'}
"""


def document_md(con, name):
    """카드 id, 문서 id, 또는 홈페이지 안내 페이지의 source 이름으로 원문을 마크다운으로 돌려준다."""
    rows = con.execute("SELECT * FROM documents WHERE id=?", (name,)).fetchall()
    if not rows and name.startswith("page"):
        rows = con.execute("SELECT * FROM documents WHERE source=? ORDER BY id", (name,)).fetchall()
    if not rows:
        return None
    first = rows[0]
    body = "\n".join(r["body"] for r in rows)
    return (f"# {first['title']}\n\n> {NOTICE}\n> 출처: {first['url']}\n> 수집일: {(first['fetched_at'] or '')[:10]}\n\n{body}\n")


def search_md(con, query, base, limit=8):
    """MCP 도구가 없는 AI 를 위한 검색. 문서 제목과 읽을 주소를 목록으로 돌려준다."""
    from . import search
    hits = [h for h in search.search(con, query) if not h["id"].startswith(("login-", "event-", "contact-"))][:limit]
    lines = [f"# 검색: {query}", "", f"> {NOTICE}", ""]
    lines += [f"- [{h['title'][:70]}]({base}/llms/{h['id']}.md)" for h in hits] or ["- 찾지 못했어요. 담당 부서에 문의하도록 안내하세요."]
    return "\n".join(lines) + "\n"


def export(con, out, base):
    """저장소에 둘 정적 사본을 만든다: llms.txt, llms/quick-reference.md, llms/<id>.md. base 는 파일이 공개될 주소."""
    from pathlib import Path
    out = Path(out)
    (out / "llms").mkdir(parents=True, exist_ok=True)
    (out / "llms.txt").write_text(index(con, base, static=True), encoding="utf-8")
    (out / "llms" / "quick-reference.md").write_text(quick_reference(base, static=True), encoding="utf-8")
    names = [r[0] for r in con.execute("SELECT id FROM documents WHERE source='card' ORDER BY id")]
    names += [r[0] for r in con.execute("SELECT DISTINCT source FROM documents WHERE source LIKE 'page%' ORDER BY source")]
    for name in names:
        text = document_md(con, name)
        if text:
            (out / "llms" / f"{name}.md").write_text(text, encoding="utf-8")
    return len(names)


if __name__ == "__main__":
    from . import store
    raw = "https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main"
    print(export(store.connect(), ".", raw), "개 문서를 내보냈습니다")
