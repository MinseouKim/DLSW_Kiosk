import re
from datetime import datetime

from app import store
from app.contracts import Document
from app.crawl import parse_contacts, parse_events, split_articles
from app.menu import menu_documents
from app.period import describe_period, period_status


def doc(i, body="본문"):
    return Document(f"s-{i}", "s", "leave", "휴학", body, "https://example.test")


def test_store_roundtrip_and_keeps_data_on_empty_result():
    con = store.connect(":memory:")
    store.replace(con, [doc(1)])
    assert store.replace(con, []) == 0
    assert [d.id for d in store.documents(con, "leave")] == ["s-1"]


def test_contacts_follow_rowspan():
    table = ('<table><tr><td rowspan="2">교육행정팀</td><td>학적</td><td rowspan="2">본부</td>'
             '<td>467-4713</td></tr><tr><td>성적</td><td>467-4714</td></tr></table>')
    got = parse_contacts(table, "u")
    assert [(c.department, c.task, c.phone) for c in got] == [
        ("교육행정팀", "학적", "031-467-4713"), ("교육행정팀", "성적", "031-467-4714")]


def test_events_and_articles():
    item = {"START_Y": "2026", "START_M": "12", "START_D": "31",
            "END_Y": "2027", "END_M": "01", "END_D": "13", "SUBJECT": "동계 계절학기"}
    assert parse_events([item], "u")[0].end == "2027-01-13"
    text = "머리말\n제1조(목적) 가\n제2조(휴학) 나\n부 칙\n제1조(시행일) 다"
    assert [h for h, _ in split_articles(text)] == ["제1조(목적)", "제2조(휴학)"]


def test_period_status_uses_deadline_time():
    at = lambda d, h=0, m=0: datetime(2026, 12, d, h, m)
    start, end = "2026-12-10", "2026-12-20 18:00"
    got = [period_status(start, end, now) for now in (at(9), at(15), at(20, 18), at(20, 18, 1))]
    assert got == ["예정", "진행 중", "오늘 마감", "지남"]


def test_unknown_deadline_time_is_not_invented():
    got = describe_period("2026-12-28", "2026-12-30", datetime(2026, 12, 30, 23, 0))
    assert got["status"] == "오늘 마감"
    assert got["end"] == "2026년 12월 30일(수)까지"
    assert describe_period("2026-12-28 15:00", "2026-12-30 15:00", datetime(2026, 12, 1))[
        "end"] == "2026년 12월 30일(수) 15:00까지"


def test_menu_has_prices_but_no_daily_menu():
    docs = {d.id: d for d in menu_documents()}
    assert not any("닭볶음탕" in d.body for d in docs.values())
    assert "돈코츠라멘 7,900원" in docs["menu-멘쇼쿠도"].body
    assert docs["menu-서울뼈해장국"].body.count("키오스크에서만") == 1
    assert docs["cafe-0"].url.startswith("https://map.naver.com/")


def test_search_returns_upcoming_events_before_past_ones():
    from app import search
    from app.contracts import Event
    con = store.connect(":memory:")
    store.replace(con, [Event("2020-02-01", "2020-02-01", "학위수여식", "", "u1"),
                        Event("2099-02-11", "2099-02-11", "학위수여식", "", "u2")])
    hits = search.search(con, "학위수여식 언제 해?")
    assert [h["url"] for h in hits] == ["u2", "u1"]
    assert "예정" in hits[0]["snippet"] and hits[0]["id"].startswith("event-")


def test_graduation_credit_question_asks_for_login():
    from app import search
    hits = search.search(store.connect(":memory:"), "졸업하려면 학점 몇 개 남았어?")
    assert hits and hits[0]["login_required"]


def test_events_only_appear_when_dates_are_asked():
    from app import search
    from app.contracts import Event
    con = store.connect(":memory:")
    store.replace(con, [Event("2099-01-11", "2099-01-22", "복학 신청 기간", "", "u")])
    store.replace(con, [doc(1, "복학은 학생포털에서 신청")])
    asked = search.search(con, "복학 신청 기간이 언제야?")
    plain = search.search(con, "복학 신청 방법 알려줘")
    assert any(h["id"].startswith("event-") for h in asked)  # 로그인 안내가 맨 앞에 올 수 있다
    assert not any(h["id"].startswith("event-") for h in plain)


def test_phone_hit_only_for_phone_questions_and_rare_words_rank_higher():
    from app import search
    from app.contracts import Contact
    con = store.connect(":memory:")
    store.replace(con, [Contact("교육행정팀", "031-467-4713", "학적(휴학, 복학)", "u")])
    store.replace(con, [Document("a", "s", "notice", "신청 안내", "신청 신청 신청 일반 안내", "u1"),
                        Document("b", "s", "scholarship", "국가근로장학 안내", "국가근로장학 신청", "u2")])
    assert search.search(con, "복학 문의는 어디에 전화해?")[0]["id"].startswith("contact-")
    assert not any(h["id"].startswith("contact-") for h in search.search(con, "복학 방법"))
    assert search.search(con, "국가근로장학 신청 방법")[0]["id"] == "b"  # 흔한 '신청'보다 드문 '국가근로장학'이 우선
    assert search.search(con, "휴학이나 복학 얘기")[0:0] == []  # 조사 '이나'를 떼도 오류 없이 동작


def test_unknown_words_return_nothing():
    from app import search
    con = store.connect(":memory:")
    store.replace(con, [doc(1)])
    assert search.search(con, "우주선 주차권 발급") == []


def test_search_variants_and_dedupe(tmp_path):
    """개강일→개강, 띄어쓰기 무시, 장학금→장학 전화번호."""
    from app import search
    from app.contracts import Contact, Event
    con = store.connect(tmp_path / "t.db")
    store.replace(con, [Event("2027-03-02", "2027-03-02", "1학기 개강", "", "u")])
    store.replace(con, [Contact("학생복지팀", "031-467-4721", "교내장학, 교내근로", "u")])
    store.replace(con, [doc(1, "기타 안내")])
    assert any("개강" in h["title"] for h in search.search(con, "1학기 개강일 알려줘"))
    assert any(h["id"].startswith("contact-") for h in search.search(con, "장학금 담당 전화번호"))
    assert search.flat("복학 신청") == search.flat("복학신청")


def test_closed_postings_rank_last_and_grade_login_is_narrow(tmp_path):
    """[마감] 공고는 진행 중인 공고 뒤로, '성적' 한 단어만으로는 로그인 안내가 붙지 않는다."""
    from app import search
    con = store.connect(tmp_path / "t.db")
    store.replace(con, [Document("a", "board9", "notice", "[마감] 영상디자인과 교내근로 학생 모집", "교내근로 모집 신청", "u1"),
                        Document("b", "board9", "notice", "정보보안팀 교내근로 학생 모집", "교내근로 모집 신청", "u2")])
    ids = [h["id"] for h in search.search(con, "교내근로 모집 있어?")]
    assert ids.index("b") < ids.index("a")
    assert not any(h["login_required"] for h in search.search(con, "재수강 성적 몇점까지 가능해"))
    assert any(h["login_required"] for h in search.search(con, "내 성적 알려줘"))


def test_contact_for_needs_two_topic_words(tmp_path):
    """연락처 보충은 주제 단어가 둘 이상 맞을 때만 한다. 틀린 번호는 없는 것보다 나쁘다."""
    from app import search
    from app.contracts import Contact
    con = store.connect(tmp_path / "t.db")
    store.replace(con, [Contact("취업팀", "031-467-4525", "취업상담 및 채용정보 관리", "u"),
                        Contact("교양·직업교육센터", "031-467-4552", "교양교육, 학사경고 교양", "u")])
    assert search.contact_for(con, "취업 상담 어떻게 해?") == "취업팀 031-467-4525"
    assert search.contact_for(con, "학사경고 받으면?") == ""


def test_contact_table_ids_and_lookup():
    from app.contracts import Contact
    con = store.connect(":memory:")
    store.replace(con, [Contact("교육행정팀", "031-467-4710", "교육행정팀장", "u", "대학본부 1층"),
                        Contact("교육행정팀", "031-467-4714", "수강, 성적", "u", "대학본부 1층")])
    text, lookup = store.contact_table(con)
    assert "팀장" not in text and "재수강" in text            # 직책 줄은 빼고 별칭은 더한다
    assert "031-467-4714" not in text                          # AI 에게는 번호를 주지 않는다
    assert lookup["c1"] == "교육행정팀 031-467-4714 (대학본부 1층)"


def test_cards_ground_facts_in_sources_and_rank_first():
    """안내 카드는 원문 링크를 달고 있고, 모든 카드에 문의 번호가 있으며, 검색에서 앞에 나온다."""
    from app import search
    from app.cards import card_documents
    con = store.connect(":memory:")
    cards = card_documents()
    assert all(re.match(r"https://(www|coss)\.daelim\.ac\.kr/", c.url) and "031-467-" in c.body for c in cards)
    store.replace(con, cards)
    store.replace(con, [doc(9, "출결 결석 안내 일반 공지")])
    assert search.search(con, "출결 결석 몇번까지 해도 되나요?")[0]["id"] == "card-attendance"
