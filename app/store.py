import re
import sqlite3
from dataclasses import astuple, fields
from datetime import datetime
from pathlib import Path

from .contracts import Contact, Document, Event

DB = Path(__file__).resolve().parent.parent / "data" / "daelim.db"
TABLES = {Document: "documents", Event: "events", Contact: "contacts"}


def connect(path=DB):
    if path != ":memory:":
        Path(path).parent.mkdir(exist_ok=True)
    con = sqlite3.connect(path, check_same_thread=False)
    con.row_factory = sqlite3.Row
    for cls, name in TABLES.items():
        cols = ", ".join(f'"{f.name}"' for f in fields(cls))
        key = ', PRIMARY KEY("id")' if cls is Document else ""
        con.execute(f"CREATE TABLE IF NOT EXISTS {name} ({cols}{key})")
        have = {r[1] for r in con.execute(f"PRAGMA table_info({name})")}
        for f in fields(cls):  # 새로 생긴 칸은 이전 DB 에 덧붙인다
            if f.name not in have:
                con.execute(f'ALTER TABLE {name} ADD COLUMN "{f.name}" DEFAULT ""')
    return con


# 학생이 쓰는 말로 업무를 보충한다. 번호는 바꾸지 않고, 표에서 맞는 줄을 찾기 쉽게 설명만 더한다
ALIASES = {
    "031-467-4714": "재수강, 수강신청, 성적",
    "031-467-4715": "졸업예정·재학·성적 증명서 발급",
    "031-467-4712": "출결, 결석, 출석인정",
    "031-467-4713": "등록금 납부확인서·고지서 문의(등록금 공지의 문의처)",
    "031-467-4773": "도서관 전자자료, 졸업생 이용",
    "031-467-4778": "학생메일, 이메일, 이메일 계정, Office365, 와이파이, 포털 비밀번호",
    "031-467-4699": "학생식당, 푸드코트, 학식, 식당 운영",
    "031-467-4640": "통학버스 문의, 미래자동차 사업단",
    "031-467-4734": "방학 중 식당 운영시간 문의(학생이 알려 준 번호)",
    "031-467-4720": "학생증 분실·재발급, 학생복지팀 대표",
}
TITLE_ROW = r"(팀장|센터장|파트리더|단장|처장|원장|실장|학장|부장|소장|관장)$"


def contact_table(con):
    """연락처를 AI 가 훑어볼 표(번호표 + 부서 + 업무)와, 번호표로 전화·위치를 찾는 사전으로 만든다.

    AI 는 번호표(c12)만 고르고 전화·위치는 코드가 붙인다. 번호를 잘못 옮겨 쓸 수 없고 표도 짧아진다."""
    rows = {}
    for r in con.execute("SELECT * FROM contacts"):
        if re.search(TITLE_ROW, r["task"].strip()) and r["phone"].split(",")[0].strip() not in ALIASES:
            continue  # 학생이 전화할 일이 없는 직책 줄은 뺀다
        key = (r["department"], r["phone"], r["place"] or "")
        tasks = rows.setdefault(key, [])
        if r["task"] not in tasks:
            tasks.append(r["task"])
    lines, lookup = [], {}
    for n, ((dept, phone, place), tasks) in enumerate(rows.items(), 1):
        extra = ALIASES.get(phone.split(",")[0].strip())
        lines.append(f"c{n} {dept} | {'; '.join(tasks)}" + (f" ({extra})" if extra else ""))
        lookup[f"c{n}"] = f"{dept} {phone}" + (f" ({place})" if place else "")
    return "\n".join(lines), lookup


def replace(con, items, where=None):
    """같은 종류의 기존 행을 새 것으로 바꾼다. 새 결과가 비면 아무것도 지우지 않는다."""
    if not items:
        return 0
    cls = type(items[0])
    name = TABLES[cls]
    now = datetime.now().isoformat(timespec="seconds")
    with con:
        if cls is Document:
            for item in items:
                item.fetched_at = item.fetched_at or now
            con.execute("DELETE FROM documents WHERE source=?", (items[0].source,))
        else:
            con.execute(f"DELETE FROM {name}" + (f" WHERE {where}" if where else ""))
        marks = ",".join("?" * len(fields(cls)))
        con.executemany(f"INSERT OR REPLACE INTO {name} VALUES ({marks})",
                        [astuple(i) for i in items])
    return len(items)


def documents(con, category=None):
    sql = "SELECT * FROM documents" + (" WHERE category=?" if category else "")
    return [Document(**dict(r)) for r in con.execute(sql, (category,) if category else ())]
