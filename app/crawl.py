"""daelim.ac.kr 공개 페이지 수집. 실행: uv run python -m app.crawl"""
import html
import io
import json
import re
import time
from html.parser import HTMLParser
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from pypdf import PdfReader

from . import store
from .contracts import Contact, Document, Event
from .menu import menu_documents
from .portal import portal_documents
from .cards import card_documents

BASE = "https://www.daelim.ac.kr"
PAGES = {890: ("season", "계절학기 안내"), 770: ("return", "복학 안내"), 780: ("leave", "휴학 안내"),
         1010: ("scholarship", "장학 안내"), 1450: ("cafeteria", "식당 이용안내"),
         760: ("course", "수강 안내(수강신청·변경·포기·재수강)"), 5300: ("minor", "학과형 소단위전공과정"),
         5310: ("minor", "사업형 소단위전공과정")}
SHUTTLE = "https://coss.daelim.ac.kr/fae/cms/FrCon/index.do?MENU_ID=320"
# (MENU_ID, BOARD_SEQ, 기본 분류, 읽을 쪽 수)
BOARDS = [(900, 8, "notice", 8), (990, 9, "scholarship", 2), (30, 1, "notice", 3)]
BOARD_CATEGORY = {"계절학기": "season", "재입학": "readmission", "복학": "return",
                  "휴학": "leave", "학사일정": "calendar", "주요학사일정": "calendar"}
RULE_MENUS = (2830, 2840)


def fetch(url, data=None):
    time.sleep(0.4)  # 학교 서버에 부담을 주지 않는다
    body = urlencode(data).encode() if data else None
    with urlopen(Request(url, body, {"User-Agent": "generic-client/1.0"}), timeout=30) as res:
        return res.read()


def page_url(menu):
    return f"{BASE}/cms/FrCon/index.do?MENU_ID={menu}"


class Text(HTMLParser):
    BREAK = {"tr", "p", "li", "div", "br", "h1", "h2", "h3", "h4", "h5", "dt", "dd", "table"}

    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in self.BREAK:
            self.out.append("\n")
        elif tag in ("td", "th"):
            self.out.append(" | ")
        elif tag == "img":
            self.out.append(f" {dict(attrs).get('alt') or ''} ")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data.replace("\n", " "))


def to_text(markup):
    p = Text()
    p.feed(markup)
    lines = (re.sub(r"\s+", " ", l).strip(" |") for l in "".join(p.out).split("\n"))
    return "\n".join(l for l in lines if l)


def chunks(text, size=800):
    part = ""
    for line in text.split("\n"):
        if part and len(part) + len(line) > size:
            yield part.strip()
            part = ""
        while len(line) > size:
            yield line[:size]
            line = line[size:]
        part += line + "\n"
    if part.strip():
        yield part.strip()


def content_of(markup):
    start = markup.index('class="pageTit"')
    start = markup.rfind("<", 0, start)
    end = markup.find('class="charge"', start)
    return markup[start:markup.rfind("<", 0, end) if end > 0 else None]


def docs(source, category, title, text, url, published=None):
    return [Document(f"{source}-{n}", source, category, title, part, url, published)
            for n, part in enumerate(chunks(text))]


def crawl_page(menu, category, title):
    markup = content_of(fetch(page_url(menu)).decode("utf-8", "ignore"))
    return docs(f"page{menu}", category, title, to_text(markup), page_url(menu))


def crawl_shuttle():
    """통학버스는 사업단 사이트(다른 주소)에 있다. 본문 처리는 학교 홈페이지와 같다."""
    markup = content_of(fetch(SHUTTLE).decode("utf-8", "ignore"))
    return docs("page-coss320", "shuttle", "통학버스 안내(안양역·범계역)", to_text(markup).split("\n학과홈페이지")[0], SHUTTLE)  # 아래 사이트 메뉴는 뺀다


def crawl_board(menu, board, default, pages):
    """게시판 한 곳. 글마다 source 가 같도록 한 번에 모아 돌려준다."""
    found = []
    for page in range(1, pages + 1):
        raw = fetch(f"{BASE}/ajaxf/FrBoardSvc/BBSViewList.do", {
            "pageNo": page, "pagePerCnt": 15, "MENU_ID": menu, "CONTENTS_NO": "",
            "SITE_NO": 2, "BOARD_SEQ": board})
        for post in json.loads(raw)["data"]["list"]:
            if post.get("SECRET_YN") == "Y":
                continue
            seq = post["BBS_SEQ"]
            url = (f"{BASE}/cms/FrBoardCon/BoardView.do?MENU_ID={menu}&SITE_NO=2"
                   f"&BOARD_SEQ={board}&BBS_SEQ={seq}")
            title = html.unescape(post["SUBJECT"])
            text = f"{title}\n{to_text(post.get('CONTENTS') or '')}"
            category = BOARD_CATEGORY.get(post.get("CATEGORY_NM"), default)
            for doc in docs(f"board{board}-{seq}", category, title, text, url,
                            post.get("WRITE_DATE")):
                doc.source = f"board{board}"
                found.append(doc)
    return list({d.id: d for d in found}.values())  # 상단 고정 글 중복 제거


def split_articles(text):
    """'제N조(제목)' 단위로 나눈다. 첫 조 앞부분은 버린다."""
    first = re.search(r"(?m)^\s*제\s*1\s*조\s*\(", text)
    if first:  # 부칙부터는 버린다. 조 번호가 다시 1부터라 본문과 섞인다
        end = re.compile(r"(?m)^\s*부\s*칙").search(text, first.end())
        text = text[:end.start()] if end else text
    parts = re.split(r"(?m)^\s*(?=제\s*\d+\s*조(?:의\s*\d+)?\s*\()", text)
    out = []
    for part in parts[1:]:
        head = re.match(r"제\s*\d+\s*조(?:의\s*\d+)?\s*\([^)]*\)", part)
        if head:
            out.append((head.group(0), part.strip()))
    return out


def crawl_rule(menu):
    markup = fetch(page_url(menu)).decode("utf-8", "ignore")
    m = re.search(r"FILE_ORG_NM=\"\+encodeURI\(encodeURIComponent\('([^']+)'\)\)\+\"&FILE_NM=([^\"]+\.pdf)", markup)
    if not m:
        raise ValueError(f"PDF 링크를 못 찾음: MENU_ID={menu}")
    name, path = m.groups()
    pdf = fetch(f"{BASE}/ajaxfile/CmnFileCpnt/FileDownload.do?FILE_ORG_NM={quote(name)}&FILE_NM={path}")
    text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages)
    found = []
    for n, (head, body) in enumerate(split_articles(text)):
        for k, part in enumerate(chunks(body)):
            found.append(Document(f"rule{menu}-{n}-{k}", f"rule{menu}", "rule",
                                  f"{name.removesuffix('.pdf')} {head}", part, page_url(menu)))
    return found


class Grid(HTMLParser):
    """첫 번째 표를 rowspan, colspan 을 풀어 격자로 읽는다."""

    def __init__(self):
        super().__init__()
        self.rows, self.spans, self.cell, self.done = [], {}, None, False

    def handle_starttag(self, tag, attrs):
        if self.done:
            return
        if tag == "tr":
            self.row, self.col = [], 0
        elif tag in ("td", "th"):
            a = dict(attrs)
            self.cell = ["", int(a.get("rowspan") or 1), int(a.get("colspan") or 1)]
        elif tag == "br" and self.cell:
            self.cell[0] += " "

    def fill(self):
        while self.col in self.spans:
            text, left = self.spans.pop(self.col)
            self.row.append(text)
            if left > 1:
                self.spans[self.col] = (text, left - 1)
            self.col += 1

    def handle_data(self, data):
        if self.cell:
            self.cell[0] += data

    def handle_endtag(self, tag):
        if self.done:
            return
        if tag in ("td", "th") and self.cell:
            self.fill()
            text, down, across = " ".join(self.cell[0].split()), self.cell[1], self.cell[2]
            for _ in range(across):
                self.row.append(text)
                if down > 1:
                    self.spans[self.col] = (text, down - 1)
                self.col += 1
            self.cell = None
        elif tag == "tr":
            self.fill()
            self.rows.append(self.row)
        elif tag == "table":
            self.done = True


def parse_contacts(markup, url):
    grid = Grid()
    grid.feed(markup)
    found = []
    for row in grid.rows:  # 소속, 업무/직책, 위치, 전화번호, FAX
        if len(row) >= 4 and re.search(r"\d{3,4}-\d{4}", row[3]):
            phone = row[3] if row[3].startswith("0") else f"031-{row[3]}"
            last = found[-1] if found else None
            if last and (last.department, last.phone) == (row[0], phone):
                if row[1] not in last.task:  # 두 줄로 나뉜 업무를 합친다
                    last.task += f" {row[1]}"
            else:
                found.append(Contact(row[0], phone, row[1], url, row[2]))
    return found


def parse_events(items, url):
    day = lambda i, k: f"{i[k + '_Y']}-{i[k + '_M']}-{i[k + '_D']}"
    return [Event(day(i, "START"), day(i, "END"), i["SUBJECT"], i.get("DEPT_TYPE") or "", url)
            for i in items]


def crawl_events(years=(2026, 2027)):
    found = []
    for year in years:
        raw = fetch(f"{BASE}/ajaxf/FrScheduleSvc/ScheduleListData.do",
                    {"SCH_YEAR": year, "SCH_DEPT_CD": "2"})
        found += parse_events(json.loads(raw)["data"], page_url(940))
    return found


def main():
    con = store.connect()
    jobs = [(f"page{m}", lambda m=m, v=v: crawl_page(m, *v)) for m, v in PAGES.items()]
    jobs += [(f"board{b[1]}", lambda b=b: crawl_board(*b)) for b in BOARDS]
    jobs += [(f"rule{m}", lambda m=m: crawl_rule(m)) for m in RULE_MENUS]
    jobs += [("coss320", crawl_shuttle), ("yammi", menu_documents),
             ("portal", portal_documents),
             ("cards", card_documents),
             ("events", crawl_events),
             ("contacts", lambda: parse_contacts(
                 content_of(fetch(page_url(310)).decode("utf-8", "ignore")), page_url(310)))]
    failed = []
    for name, job in jobs:
        try:
            count = store.replace(con, job())
        except Exception as error:  # 한 출처가 실패해도 나머지는 계속한다
            count, note = 0, f"{type(error).__name__}: {error}"
        else:
            note = "" if count else "결과 없음"
        if note:
            failed.append(name)
        print(f"{name:10} {count:5} {note}")
    print("실패:", ", ".join(failed) or "없음")


if __name__ == "__main__":
    main()
