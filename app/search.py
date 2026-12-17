"""단어 일치 검색. 저장 문서가 적어 전부 읽고 점수를 매긴다."""
import math
import re
from datetime import date, datetime, timedelta

from . import store
from .contracts import LOGIN_SERVICES, SearchHit
from .period import period_status

PARTICLES = re.compile(r"(이나|이랑|한테|에서|으로|에게|까지|부터|처럼|보다|이란|하려면|하면|하는|하나요|할|은|는|이|가|을|를|에|의|로|도|요|해|하)$")
STOPWORDS = {"어떻게", "언제", "어디", "어디서", "뭐야", "무엇", "알려줘", "알려", "해줘", "해", "하고",
             "싶어", "있어", "돼", "되나", "좀", "내", "나", "대림대", "대림대학교", "방법", "기간",
             "지금", "받고", "싶은데", "있나", "있어요", "해야", "되나요", "뽑아", "채워", "어케", "알려주세요", "가능", "가능한", "해요", "해도", "몇점", "뭐예", "받으", "받으면", "받으면서", "되나요", "까지", "몇번", "몇회", "몇"}
MAX_HITS, SNIPPET, MAX_EVENTS = 5, 500, 2
PHONE_WORDS = ("전화", "연락", "번호", "문의")
LAW_WORDS = ("학칙", "규정", "조항", "조문", "몇 조", "몇조")
WHERE_WORDS = ("어디", "상담", "누구", "담당")  # 전화번호를 말하지 않아도 부서를 찾는 질문
HOW_WORDS = ("어떻게", "방법", "어디", "메뉴")  # 절차나 위치를 묻는 말: 단계별 메뉴 경로가 있는 포털 안내가 도움이 된다
SYNONYMS = (("몇 번", "횟수"), ("몇번", "횟수"), ("몇 회", "횟수"), ("몇회", "횟수"), ("출결", "출석"), ("뽑아", "발급"), ("뽑는", "발급"),  # 말로 하는 표현
            ("졸업식", "학위수여식"), ("겨울방학", "동계 방학"), ("여름방학", "하계 방학"), ("시작일", "개시일"))  # 학교에서 쓰는 말
DATE_WORDS = ("언제", "기간", "일정", "날짜", "마감", "까지", "며칠", "개강", "종강", "방학", "연휴")  # 날짜를 묻는 말


def terms(query):
    found = ["P/F"] if re.search(r"[Pp]\s*/\s*[Ff]", query) else []  # 한 글자씩 끊기는 말은 그대로 둔다
    for word in re.findall(r"[가-힣A-Za-z0-9]+", query):
        if word in STOPWORDS:
            continue
        for _ in range(2):  # '방학에도' → '방학에' → '방학' 처럼 두 번까지 뗀다
            stem = PARTICLES.sub("", word)
            word = stem if len(stem) >= 2 else word
        if word in STOPWORDS:
            continue
        if len(word) >= 2 and word not in STOPWORDS:
            if len(word) > 3 and word.endswith("증명서"):
                found += ["증명서", "증명"]  # 졸업예정증명서 → 졸업예정 + 증명서. 긴 말이 규정에만 있어 점수를 독점하지 않게 한다
                continue
            found.append(word)
            if len(word) >= 3 and word.endswith("일") and not word.endswith("요일"):
                found.append(word[:-1])  # 개강일, 마감일 처럼 날짜를 뜻하는 '일'을 뗀 말도 함께 찾는다
    return list(dict.fromkeys(found))


def snippet(body, words):
    at = min((body.find(w) for w in words if w in body), default=0)  # 띄어쓰기가 다르면 처음부터 보여준다
    start = max(0, at - 100)
    return body[start:start + SNIPPET]


K1, B = 1.2, 0.75   # BM25 의 표준값: 단어 반복의 효과 한도, 문서 길이 보정 세기



def flat(text):
    """날짜 표기를 맞추고 띄어쓰기를 없앤다. '복학신청'과 '복학 신청'을 같게 본다."""
    return re.sub(r"\s+", "", re.sub(r"(\d+)월 (\d+)일", r"\1월\2일", text))


def idf_of(texts, words):
    """흔한 단어(신청, 안내)는 가볍게, 드문 단어(국가근로장학)는 무겁게.

    문서에 없는 말은 앞부분만으로 다시 찾는다(개강일→개강, 휴학하려면→휴학). 끝내 없으면 뺀다."""
    total, table = len(texts), {}
    for word in words:
        counts = {word[:end]: sum(word[:end] in t for t in texts) for end in range(len(word), 1, -1)}
        if counts[word]:
            best = word
        else:  # 앞부분 중 자료에 가장 많이 나오는 것. 우연히 있는 토막("신청하")보다 흔한 낱말("신청")을 고른다
            best = max(counts, key=counts.get)
            if not counts[best]:
                continue
        n = counts[best]
        table.setdefault(best, math.log(1 + (total - n + 0.5) / (n + 0.5)))
    return table


def contains(text, word):
    return word in text


def loosely(text, word):
    """장학금 질문이 '교내장학' 항목에 맞도록, 단어의 앞부분(두 글자 이상)만 들어 있어도 맞는 것으로 본다."""
    return any(word[:end] in text for end in range(len(word), 1, -1))


def covered(text, idf, has=contains):
    """질문 단어 중 맞는 것의 IDF 합. 클수록 질문과 잘 맞는 것이다."""
    return sum(v for w, v in idf.items() if has(text, w))


def enough(text, idf, has=contains):
    """후보로 삼을지: 질문 단어의 절반 이상이 들어 있는가. 드문 단어 하나가 후보를 막지 않게 개수로 센다."""
    return len([w for w in idf if has(text, w)]) >= max(1, math.ceil(len(idf) / 2) - (len(idf) == 3))


def event_hits(con, words, idf):
    """학사일정 제목에 질문의 특이한 단어가 맞는 일정. 앞으로 올 일정이 먼저 나온다."""
    today, now = f"{date.today():%Y-%m-%d}", datetime.now()
    found = [(covered(flat(e["title"]), idf), e) for e in con.execute('SELECT * FROM events ORDER BY "start"')
             if enough(flat(e["title"]), idf)]
    # 질문과 더 잘 맞는 일정이 먼저, 같으면 앞으로 올 일정이 먼저
    found = [e for c, e in sorted(found, key=lambda x: (-round(x[0], 2), x[1]["end"] < today,
             x[1]["start"] if x[1]["end"] >= today else x[1]["end"]))]
    return [SearchHit(id=f"event-{e['start']}-{n}", title=f"학사일정: {e['title']}",
                      snippet=f"{e['start']} ~ {e['end']} ({period_status(e['start'], e['end'], now)})",
                      url=e["url"], fetched_at="", login_required=False)
            for n, e in enumerate(found[:MAX_EVENTS])]


def contact_hits(con, idf, at_least=1):
    """전화번호를 묻는 질문이면 업무가 맞는 부서 전화번호를 한 건 넣는다."""
    topic = {w: v for w, v in idf.items() if not any(p in w for p in PHONE_WORDS + ("담당",))}
    if not topic:
        return []
    rows = []
    for c in con.execute("SELECT * FROM contacts"):
        text = flat(f"{c['department']} {c['task']}")
        if enough(text, topic, loosely) and len([w for w in topic if loosely(text, w)]) >= at_least:
            rows.append((covered(text, topic, loosely), c))
    return [SearchHit(id=f"contact-{c['phone']}", title=f"{c['department']} 전화번호 ({c['task']})",
                      snippet=f"{c['department']} {c['task']} {c['phone']}", url=c["url"],
                      fetched_at="", login_required=False)
            for _, c in sorted(rows, key=lambda r: -r[0])[:1]]


def search(con, query, category=None):
    hits = [SearchHit(id=f"login-{n}", title=name, snippet="로그인해야 확인할 수 있습니다.",
                      url=url, fetched_at="", login_required=True)
            for n, (keys, name, url) in enumerate(LOGIN_SERVICES) if any(k in query for k in keys)]
    for name, offset in (("오늘", 0), ("내일", 1)):  # 식단과 일정은 날짜로 적혀 있다
        day = date.today() + timedelta(days=offset)
        query = query.replace(name, f" {day.month}월 {day.day}일 ")
    query = re.sub(r"(\d+)월 (\d+)일", r"\1월\2일", query)
    for spoken, written in SYNONYMS:  # 말로 하는 표현을 자료에 적힌 말로 바꾼다
        query = query.replace(spoken, f" {spoken} {written} ")
    words = terms(query)
    if not words:
        return hits
    docs = [(doc, flat(doc.title), flat(doc.body)) for doc in store.documents(con, category)]
    events = [flat(e["title"]) for e in con.execute("SELECT title FROM events")] if category is None else []
    phones = [flat(f"{c['department']} {c['task']}") for c in con.execute("SELECT * FROM contacts")] if category is None else []
    idf = idf_of([t + b for _, t, b in docs] + events + phones, words)
    if not idf:  # 질문 단어가 어떤 자료에도 없으면 찾을 것이 없다
        return hits
    if category is None:
        if any(w in query for w in DATE_WORDS):  # 날짜를 묻지 않는데 일정이 앞자리를 차지하지 않게 한다
            hits += event_hits(con, words, idf)
        if any(w in query for w in PHONE_WORDS):
            hits += contact_hits(con, idf)
        elif any(w in query for w in WHERE_WORDS):
            hits += contact_hits(con, idf, at_least=2)
    average = sum(len(t) + len(b) for _, t, b in docs) / (len(docs) or 1)
    main = max(idf, key=idf.get)  # 질문에서 가장 특이한 단어
    scored = []
    for doc, title, body in docs:
        if not enough(title + body, idf):
            continue
        score = 0
        for w in idf:
            tf = body.count(w) + 3 * title.count(w)  # 제목에 있으면 본문 세 번 나온 것으로 본다
            score += idf[w] * tf * (K1 + 1) / (tf + K1 * (1 - B + B * (len(title) + len(body)) / average))
        score += 2 * doc.source.startswith("page")  # 안내 페이지는 늘 최신 기준이다
        if doc.source == "card" and any(w in title for w in idf) and len([w for w in idf if w in title + body]) >= 2:
            score += 3  # 원문에서 확인해 학생 말로 정리한 안내 카드는 원문 조각보다 앞에 둔다. 제목에 질문 단어가 있고 단어가 둘 이상 맞을 때만
        elif doc.source == "card" and not any(w in title for w in idf):
            score -= 3  # 카드 본문에만 질문 단어가 스치는 경우는 뒤로 민다 (예: 일정 카드가 '전과'만으로 앞에 나오는 것)
        if title.startswith("[마감]") and "마감" not in query:
            score -= 8  # 끝난 모집이 진행 중인 모집보다 앞에 나오지 않게 한다
        if doc.source.startswith("rule") and not any(w in query for w in LAW_WORDS):
            score -= 3 if any(w in query for w in HOW_WORDS) else 1  # 학생은 조문이 아니라 안내·공지를 먼저 보고 싶어 한다. 안내가 없으면 그대로 규정이 나온다
        if doc.source == "portal" and any(w in query for w in HOW_WORDS) and main in title:
            score += 3  # 절차를 묻는 질문에는 메뉴 경로가 적힌 포털 안내를 앞에 둔다. 제목에 핵심 단어가 있을 때만
        if doc.published_at:  # 지난해 공지보다 올해 공지가 먼저 나오게 한다
            score -= 2 * max(0, date.today().year - int(doc.published_at[:4]))
        scored.append((score, doc.published_at or "9999", doc))
    scored.sort(key=lambda s: (s[0], s[1]), reverse=True)
    per_url, seen_docs = {}, set()
    for _, _, doc in scored:
        if len(hits) >= MAX_HITS:
            break
        whole = re.sub(r"-\d+$", "", doc.id)  # 같은 공고의 -0, -1, -2 조각이 자리를 나눠 갖지 않게 한다
        if whole in seen_docs or per_url.get(doc.url, 0) >= 2:
            continue
        seen_docs.add(whole)
        per_url[doc.url] = per_url.get(doc.url, 0) + 1
        title = doc.title + (f" ({doc.published_at} 게시)" if doc.published_at else "")
        hits.append(SearchHit(id=doc.id, title=title, snippet=snippet(doc.body, list(idf)),
                              url=doc.url, fetched_at=doc.fetched_at, login_required=False))
    return hits


def contact_for(con, query):
    """AI 가 연락처를 비워 둔 답에 붙일 부서 번호. 질문 주제와 업무가 맞는 연락처 자료에서만 가져온다."""
    for spoken, written in SYNONYMS:
        query = query.replace(spoken, f" {spoken} {written} ")
    words = terms(query)
    texts = [flat(f"{c['department']} {c['task']}") for c in con.execute("SELECT * FROM contacts")]
    idf = idf_of(texts, words)
    hits = contact_hits(con, idf, at_least=2) if idf else []
    if not hits:
        return ""
    row = con.execute("SELECT department, phone FROM contacts WHERE phone=?", (hits[0]["id"][len("contact-"):],)).fetchone()
    return f"{row['department']} {row['phone']}" if row else ""
