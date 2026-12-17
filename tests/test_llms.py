from fastapi.testclient import TestClient

from app import llms, store
from app.cards import card_documents
from app.contracts import Document
from app.web import app


def seeded(tmp_path):
    con = store.connect(tmp_path / "t.db")
    store.replace(con, card_documents())
    store.replace(con, [Document("page760-0", "page760", "course", "수강 안내", "수강신청 방법 A", "https://www.daelim.ac.kr/x", None, "2026-12-17T00:00:00"),
                        Document("page760-1", "page760", "course", "수강 안내", "수강포기 방법 B", "https://www.daelim.ac.kr/x", None, "2026-12-17T00:00:00")])
    return con


def test_index_lists_every_card_with_absolute_links(tmp_path):
    con = seeded(tmp_path)
    text = llms.index(con, "https://example.test")
    assert text.startswith("# Daelim University Student Services") and "Unofficial" in text
    assert "## Guide cards" in text and "## Optional" in text
    for card in card_documents():
        assert f"(https://example.test/llms/{card.id}.md)" in text
    assert "(https://example.test/llms/page760.md)" in text
    assert "(https://example.test/llms/quick-reference.md)" in text


def test_document_md_falls_back_to_korean_when_the_source_changed(tmp_path):
    con = seeded(tmp_path)
    page = llms.document_md(con, "page760")
    # the seeded body differs from the translated one, so the Korean original is returned with a notice
    assert "수강신청 방법 A" in page and "수강포기 방법 B" in page and "Collected: 2026-12-17" in page
    assert "Source: https://www.daelim.ac.kr/x" in page and "No up-to-date English translation" in page
    assert llms.document_md(con, "없는문서") is None


def test_document_md_uses_the_english_translation_while_it_matches(tmp_path):
    con = seeded(tmp_path)
    card = llms.document_md(con, "card-minor")
    assert "English translation of the Korean source" in card
    assert card.startswith("# ") and "소단위전공·복수전공" not in card.splitlines()[0]
    assert "micro-degree" in card.lower()


def test_every_card_has_a_matching_translation():
    tr = llms.load_translations()
    for card in card_documents():
        assert card.id in tr and tr[card.id]["sha"] == llms.sha(card.body), card.id


def test_quick_reference_follows_the_benchmark_structure_in_english(tmp_path):
    con = seeded(tmp_path)
    cards = con.execute("SELECT id,title,body FROM documents WHERE source='card' ORDER BY id").fetchall()
    text = llms.quick_reference("https://example.test", cards=cards)
    for heading in ("## AI Workflow", "### Decision defaults", "## 1. Answer Flow Model", "## 2. Critical", "## 3. Document Selection",
                    "## 4. Topic Selection", "## 5. Question Entry Points", "## 6. Topic Pitfalls", "## 7. Post-processing Patterns",
                    "## 8. Common Mistakes", "## 9. Reference Routing"):
        assert heading in text, heading
    assert "https://example.test/llms.txt" in text and "(https://example.test/llms/card-minor.md)" in text
    assert "Never ask for a student ID" in text or "Never ask for a student ID, name or password" in text
    assert "학번을 입력" not in text


def test_routes_serve_text_and_404(monkeypatch, tmp_path):
    con = seeded(tmp_path)
    monkeypatch.setattr("app.web.store.connect", lambda *a: con)
    client = TestClient(app)
    r = client.get("/llms.txt")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/plain") and "http://testserver/llms/card-minor.md" in r.text
    assert client.get("/llms/quick-reference.md").headers["content-type"].startswith("text/markdown")
    assert "micro-degree" in client.get("/llms/card-minor.md").text.lower()
    assert client.get("/llms/nope.md").status_code == 404
    page = client.get("/ai")
    assert page.status_code == 200 and "LLM Quick Reference" in page.text and "llms.txt" in page.text


def test_search_md_lists_readable_links(tmp_path):
    con = seeded(tmp_path)
    text = llms.search_md(con, "복수전공", "https://example.test")
    assert "(https://example.test/llms/card-minor.md)" in text
    assert "Nothing found" in llms.search_md(con, "서울대", "https://example.test")


def test_export_writes_static_files_without_server_only_links(tmp_path):
    con = seeded(tmp_path)
    out = tmp_path / "out"
    n = llms.export(con, out, "https://raw.example.test/main")
    assert n >= 1 and (out / "llms.txt").exists() and (out / "llms" / "card-minor.md").exists()
    index = (out / "llms.txt").read_text(encoding="utf-8")
    quick = (out / "llms" / "quick-reference.md").read_text(encoding="utf-8")
    assert "(https://raw.example.test/main/llms/card-minor.md)" in index
    for text in (index, quick):
        assert "/ai)" not in text and "search.md?q=휴학" not in text
