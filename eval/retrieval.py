"""검색 평가: 정답이 들어 있는 문서가 검색 상위 5개에 들어오는가. AI 를 부르지 않아 크레딧이 들지 않는다.

실행: uv run python -m eval.retrieval
gold 는 수집한 자료의 제목과 내용을 보고 먼저 정했다(검색 결과를 보고 고르지 않는다).
항목은 제목에 들어 있는 말이거나 문서 id 의 앞부분이며, 하나라도 5개 안에 있으면 맞다.
"""
from app import search, store
from eval.questions import Q

GOLD = {
    "A01": ["복학예정자 복학 신청 기간", "복학 안내"],
    "A02": ["1학기 재입학 신청 기간"],
    "A03": ["1학기 전과 신청 기간"],
    "A04": ["제48회 학위수여식"],
    "A05": ["설연휴"],
    "A06": ["동계 계절학기 성적열람 및 정정"],
    "A07": ["portal-leave", "휴학 안내"],
    "A08": ["portal-leave", "휴학 안내", "card-military-leave"],
    "A09": ["portal-leave", "휴학 안내"],
    "A10": ["교육행정팀 전화번호"],
    "A11": ["2026학년도 동계 계절학기 수강신청 안내", "card-winter-session"],
    "A12": ["2026학년도 하계 계절학기 비대면 실시간 시험 안내"],
    "A13": ["2027년 1학기 국가장학금 신청 안내(재학생용)"],
    "A14": ["2027년도 1학기 1차 국가근로장학금 신청 안내"],
    "A15": ["2026학년도 2학기 교내장학금 지급일정 안내"],
    "A16": ["2025학년도 2학기 등록금 분할납부 신청 및 납부 안내", "portal-tuition"],
    "A17": ["portal-leave", "portal-menu"],
    "A18": ["portal-scholarship"],
    "A19": ["한우사골마라탕 메뉴와 가격"],
    "A20": ["식당 이용안내", "멘쇼쿠도 메뉴와 가격", "card-cafeteria"],
}


# 검색을 고치는 동안 보지 않은 질문. 고친 검색이 처음 20개에만 맞춘 것이 아닌지 확인한다.
HELD_OUT = [
    ("1학기 개강일 알려줘", ["1학기 개강"]),
    ("2학기 수강신청 정정은 언제야?", ["2학기 수강신청 정정 기간"]),
    ("휴학은 몇 번까지 할 수 있어? 학칙에 뭐라고 되어 있어?", ["제22조(휴학기간 및 횟수)"]),
    ("복학 신청 방법 알려줘", ["복학 안내", "제25조(복학)"]),
    ("계절학기가 뭐야? 자격이 어떻게 돼?", ["계절학기 안내"]),
    ("장학금 종류가 뭐가 있어?", ["장학 안내"]),
    ("휴학 절차에 대한 학사규정 알려줘", ["제23조(휴학절차)"]),
    ("2026학년도 2학기 수강신청은 어떻게 했어?", ["2026학년도 2학기 수강신청 안내"]),
]


# 서브에이전트가 자료를 먼저 읽고 정답을 정해서 만든 질문. 검색을 고치기 전의 기준선을 잡아 둔 것이다.
AGENT = [
    ("이번 학기 기말고사 언제야?", ["2학기 기말고사"]),
    ("복학 언제까지 신청해야돼", ["복학예정자 복학 신청 기간"]),
    ("동계 계절학기 수강신청 언제야?", ["동계 계절학기 수강신청", "board8-126345"]),
    ("휴학 어떻게 해?", ["portal-leave"]),
    ("국가장학금 신청 어떻게 하고 언제까지야", ["board9-128900"]),
    ("휴학 몇 번까지 할 수 있어? 학칙 몇 조야?", ["제22조(휴학기간 및 횟수)"]),
    ("장학금 담당 전화번호 알려줘", ["학생복지팀 전화번호"]),
    ("성적 어디서 확인해", ["portal-menu"]),
    ("학식 몇시까지 해? 토요일에도 해?", ["page1450", "식당 이용안내"]),
    ("기말고사 언제 끝나? 시험기간 알려줘", ["2학기 기말고사"]),
    ("담학기 재입학 신청 언제부터 언제까지임?", ["1학기 재입학 신청 기간"]),
    ("휴학하려면 어떻게 해야 돼?", ["portal-leave", "휴학 안내"]),
    ("장학금 종류 뭐 있고 어떻게 받아?", ["장학 안내"]),
    ("교내장학 담당 전화번호 알려줘", ["학생복지팀 전화번호"]),
    ("도서관 책 장기대출 되나요?", ["장기대출서비스 안내"]),
    ("1학기 개강일 알려줘", ["1학기 개강"]),
]


# 마지막 수정 전에는 보지 못한 질문. 처음 쓸 때 정답을 자료에서 먼저 정했다.
FRESH = [
    ("재입학 신청하려면 뭐 제출해야 해?", ["재입학 신청 안내"]),
    ("하계 계절학기 수강신청 기간이 언제야?", ["하계 계절학기 수강신청", "2026학년도 하계 계절학기 수강신청 안내"]),
    ("교내근로 장학생 모집 공고 있어?", ["교내근로 학생 모집"]),
    ("등록금 납부 기간 알려줘", ["등록금 납부 기간"]),
    ("중간고사 언제 봐?", ["중간고사"]),
    ("학사규정에서 수강신청 변경 및 포기 조항 알려줘", ["제18조(수강신청 변경 및 포기)"]),
    ("겨울방학 시작일이 언제야?", ["동계 방학 개시일"]),
    ("전과 신청 자격이 어떻게 돼?", ["제27조(전과)", "제5조(전과)"]),
    ("졸업식 날짜 알려줘", ["제48회 학위수여식"]),
    ("2학기 중간고사 몇 월 며칠이야?", ["2학기 중간고사"]),
]


# Q&A 게시판의 학생 질문 주제로 서브에이전트(학생 역할)가 던진 질문. 정답은 그들이 자료에서 확인한 문서다.
STUDENT = [
    ("방학에도 교내 근로 할 수 있어요? 지금 모집하는 거 있나요?", ["board9-128918", "board9-128916", "board9-128914", "board9-128906", "board9-128917"]),
    ("취업 상담 받고 싶은데 어디서 어떻게 신청해?", ["취업팀 전화번호", "학생통합상담"]),
    ("사회봉사 1학점은 어떻게 채워?", ["board1-128487", "사회봉사"]),
    ("현장실습 신청하려면 어떻게 해야 돼?", ["card-field-practice", "board8-126342"]),
    ("졸업예정증명서 어떻게 뽑아요?", ["card-certificate"]),
    ("졸업하면 도서관 이용할 수 있어요? 외부인 등록 되나요?", ["도서관"]),
    ("출결 결석 몇번까지 해도 되나요?", ["card-attendance"]),
    ("학사경고 받으면 어떻게 되나요? 기준이 뭐예요", ["제46조"]),
    ("재수강 하고 싶은데 어케 해요? 성적 몇점까지 가능한가요", ["제12조(재수강"]),
    ("복학할 때 학점이 낮으면 신청 못 하는 경우도 있어요?", ["복학 안내"]),
    ("겨울방학에 계절학기 듣고 싶은데 신청 어떻게 해요?", ["계절학기 수강신청"]),
    ("등록금 납부확인서 어디서 출력해요?", ["portal-tuition", "납부"]),
]


def is_hit(hit, gold):
    return any(g in hit["title"] or hit["id"].startswith(g) for g in gold)


def run(verbose=True):
    con, rows = store.connect(), []
    for qid, kind, question, _ in Q:
        if kind == "login":  # 로그인 안내가 검색 결과에 있어야 한다
            hits = search.search(con, question)
            rows.append((qid, question, any(h["login_required"] for h in hits), 0, hits))
        elif qid in GOLD:
            hits = search.search(con, question)
            plain = [h for h in hits if not h["login_required"]]  # 로그인 안내는 따로 시험하므로 순위에서 뺀다
            ranks = [i + 1 for i, h in enumerate(plain) if is_hit(h, GOLD[qid])]
            rows.append((qid, question, bool(ranks), ranks[0] if ranks else 0, hits))
    answer = [r for r in rows if r[0].startswith("A")]
    ok = sum(r[2] for r in answer)
    mrr = sum(1 / r[3] for r in answer if r[3]) / len(answer)
    first = sum(r[3] == 1 for r in answer)
    login_ok = sum(r[2] for r in rows if r[0].startswith("L"))
    if verbose:
        for qid, question, hit, rank, hits in rows:
            if not hit:
                print(f"\n[놓침] {qid} {question}")
                for h in hits:
                    print("   ·", h["id"][:22].ljust(22), h["title"][:50])
    print(f"\n정답 문서가 상위 5개에 있음: {ok}/{len(answer)}   평균 순위 점수(MRR): {mrr:.2f}   1위: {first}/{len(answer)}   로그인 안내: {login_ok}/5")
    return ok, mrr


def held_out(label="본 적 없는 질문", sets=None):
    con, ranks = store.connect(), []
    for question, gold in (sets or HELD_OUT):
        plain = [h for h in search.search(con, question) if not h["login_required"]]
        ranks.append(next((i + 1 for i, h in enumerate(plain) if is_hit(h, gold)), 0))
    mrr = sum(1 / r for r in ranks if r) / len(ranks)
    print(f"[{label}] 5개 안: {sum(bool(r) for r in ranks)}/{len(ranks)}   순위 점수: {mrr:.2f}   1위: {sum(r == 1 for r in ranks)}/{len(ranks)}")


# 학생 20명 테스트(2026-12-17) 뒤에 사용자가 알려 준 자료로 채운 곳
FILLED = [
    ("복수전공 신청 어떻게 해?", ["card-minor"]),
    ("소단위 전공 몇 학점이야?", ["card-minor", "소단위전공과정"]),
    ("재수강 어떻게 해?", ["card-course-registration", "수강 안내"]),
    ("수강포기 언제까지 해야 돼?", ["card-course-registration", "수강 안내"]),
    ("통학버스 시간표 알려줘", ["card-shuttle", "통학버스 안내"]),
    ("방학에 학식 해?", ["card-cafeteria"]),
    ("한 학기에 몇 학점까지 들을 수 있어?", ["card-course-registration"]),
    ("푸드코트 지금 해?", ["card-cafeteria"]),
]


if __name__ == "__main__":
    run(verbose=False)
    held_out()
    held_out("서브에이전트 질문", AGENT)
    held_out("새 질문(2차)", FRESH)
    held_out("학생 질문", STUDENT)
    held_out("채운 자료", FILLED)
