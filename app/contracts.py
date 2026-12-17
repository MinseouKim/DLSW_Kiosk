"""A, B, C 가 함께 쓰는 형식. 바꾸려면 셋이 합의한다."""
from dataclasses import dataclass
from typing import TypedDict

CATEGORIES = ("notice", "calendar", "rule", "cafeteria", "season",
              "scholarship", "leave", "return", "readmission")


@dataclass
class Document:
    id: str
    source: str          # 수집 출처. 다시 수집할 때 이 단위로 교체한다
    category: str
    title: str
    body: str
    url: str
    published_at: str | None = None
    fetched_at: str = ""


@dataclass
class Event:
    start: str           # YYYY-MM-DD
    end: str
    title: str
    dept: str
    url: str


@dataclass
class Contact:
    department: str
    phone: str
    task: str
    url: str
    place: str = ""  # 위치. 예: 대학본부 1층


# search_info(query, category=None) 의 결과 항목. 최대 5개
class SearchHit(TypedDict):
    id: str
    title: str
    snippet: str
    url: str
    fetched_at: str
    login_required: bool


# LLM 이 돌려주는 답. 화면은 이 항목대로 그린다
class Answer(TypedDict, total=False):
    summary: str
    steps: list[str]
    period: dict          # period.describe_period() 의 결과. 마감 시각이 있으면 포함한다
    contact: str
    sources: list[dict]   # {"title": str, "url": str, "fetched_at": str}


# 로그인해야 하는 서비스: (키워드, 이름, 링크)
PORTAL = "https://pt.daelim.ac.kr/"
LOGIN_SERVICES = [
    (("성적 조회", "성적조회", "성적 확인", "성적확인", "내 성적", "성적표", "성적 어디", "성적은 어디", "성적 나왔"), "성적 조회 (학생메뉴의 금학기성적조회, 전체학기성적조회)", PORTAL),
    (("시간표",), "시간표 조회 (수업 메뉴의 학생별시간표조회)", PORTAL),
    (("장학 내역", "장학금 내역", "받은 장학"), "장학 수혜 내역 (장학 메뉴의 장학금내역조회)", PORTAL),
    (("수강신청",), "수강신청 (학생메뉴의 수강신청내역조회)", PORTAL),
    (("휴학 신청", "복학 신청"), "학적 변동 신청", PORTAL),
    (("납부확인서", "납부 확인서", "고지서"), "등록금 납부확인서·고지서 출력 (등록 메뉴)", PORTAL),
    (("학점 몇", "졸업학점", "졸업 학점", "이수 학점"), "졸업 학점 확인 (로그인 후 성적 화면에서 취득 학점을 보고, 졸업 요건은 학과 사무실에 문의)", PORTAL),
]
