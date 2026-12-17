"""menu.json(Yammi 앱 화면을 옮겨 적은 것)을 검색 문서로 바꾼다. 날짜별 식단은 학교 홈페이지에 없어 넣지 않는다."""
import json
import re
from pathlib import Path

from .contracts import Document

SOURCE = Path(__file__).with_name("menu.json")


def menu_documents():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    checked = data["checked_at"]
    note = f"{data['from']}에서 {checked[:10]} 확인."

    def doc(key, title, body):
        return Document(f"menu-{key}", "yammi", "cafeteria", title, f"{body}\n{note}",
                        f"yammi://{key}", None, checked)

    found = []
    for corner in data["corners"]:
        menu = [re.sub(r" (\d+)$", lambda m: f" {int(m[1]):,}원", item) for item in corner["menu"]]
        hours = "평일 10:00~19:00, 일요일·공휴일 휴무."
        if corner["place"] == "전산관":
            hours += " 토요일 10:00~15:00 운영."
        else:
            hours += " 토요일 휴무."
        if corner["name"] == "서울뼈해장국":
            hours += " 주문은 키오스크에서만 할 수 있다."
        found.append(doc(corner["name"], f"{corner['name']} 메뉴와 가격 (학식, {corner['place']})",
                         f"{corner['place']} 식당. {hours}\n" + "\n".join(menu)))
    cafe = data["cafe"]  # 메뉴와 시간은 담지 않고 네이버 플레이스로 안내만 한다
    places = cafe["places"] or [{"name": "대림대학교 카페", "url": cafe["url"]}]
    for n, place in enumerate(places):
        found.append(Document(f"cafe-{n}", "yammi", "cafeteria",
                              f"{place['name']} 네이버 플레이스 안내",
                              f"대림대학교에는 카페가 {cafe['count']}곳 있다. "
                              "위치와 메뉴, 영업시간은 네이버 플레이스에서 확인한다.",
                              place["url"], None, checked))
    return found
