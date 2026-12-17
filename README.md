# 대림대학교 학생서비스 MCP 서버 + 챗봇

대림대학교 학생이 자주 찾는 정보(공지, 학사일정, 학칙, 계절학기, 장학금, 휴학·복학·재입학, 식당, 포털 메뉴 위치)가
홈페이지, 포털, 식당 앱에 흩어져 있는 문제를 풀기 위해 한곳에 모아 **출처와 함께** 알려주는 프로젝트입니다.

- **MCP 서버:** Claude Code 같은 AI 도구에 연결하면 대림대 자료를 검색해서 답하게 합니다.
- **웹 챗봇:** 같은 MCP 서버를 쓰는 학생용 채팅 화면입니다.
- **토큰 절감:** 문서를 통째로 넣지 않고, 질문과 맞는 부분만 찾아 AI에게 줍니다.

> 이 자료는 수집한 시점의 안내입니다. 신청 전에는 반드시 출처 링크의 원문이나 담당 부서로 확인하세요.

처음 정리한 문제 정의는 [docs/problem-definition.md](docs/problem-definition.md)에 있습니다. 이어서 작업하는 분은 [인수인계 메모](#인수인계-메모)를 먼저 읽어 주세요.

## AI를 위한 대림대학교 자원

AI 도구가 대림대학교 안내를 더 잘 이해하도록 3가지를 제공해요.

<table>
<tr>
<td width="33%" valign="top">

### ⭐ LLM Quick Reference
AI에게 답하는 규칙과 자주 하는 실수를 한 번에 전달하는 페이지예요.

[바로 가기](#llm-quick-reference)

</td>
<td width="33%" valign="top">

### 🖥️ MCP 서버
AI가 대림대 자료를 직접 검색하게 해주는 서버예요.

[바로 가기](#ai-도구에-연결하기)

</td>
<td width="33%" valign="top">

### 🔗 llms.txt
AI에게 안내 카드와 문서의 전체 목차를 알려주는 표준 인덱스예요.

[바로 가기](#llmstxt)

</td>
</tr>
</table>

## 목차
1. [빠른 시작](#빠른-시작)
2. [AI 도구에 연결하기](#ai-도구에-연결하기)
3. [llms.txt](#llmstxt)와 [LLM Quick Reference](#llm-quick-reference)
4. [제공하는 도구와 프롬프트](#제공하는-도구와-프롬프트)
5. [활용 예시](#활용-예시)
6. [연결이 안 될 때](#연결이-안-될-때)
7. [자료와 한계](#자료와-한계)
8. [웹 챗봇 실행](#웹-챗봇-실행)
9. [개인정보](#개인정보)

## 빠른 시작

[uv](https://docs.astral.sh/uv/)와 Python 3.12 이상이 필요합니다.

```bash
git clone https://github.com/MinseouKim/DLSW_Kiosk.git
cd DLSW_Kiosk
uv sync
uv run python -m app.crawl     # 자료 수집 (처음 한 번, 이후 자료를 새로 받을 때)
```

수집한 자료는 `data/daelim.db`에 저장됩니다. 이 파일은 저장소에 포함되지 않으므로 **처음에 꼭 수집해야** 합니다.
마지막 줄에 `실패: 없음`이 나오면 끝난 것입니다.

서버만 직접 실행해 볼 때는 다음과 같이 합니다(표준 입출력 방식).

```bash
uv run python -m app.server
```

## AI 도구에 연결하기

아래 `<경로>`는 이 저장소를 받은 위치의 **절대 경로**입니다(예: `/Users/me/DLSW_Kiosk`).

### 명령 한 줄로 연결

```bash
# Claude Code
claude mcp add daelim -- uv run --directory <경로> python -m app.server

# Codex
codex mcp add daelim -- uv run --directory <경로> python -m app.server

# Gemini CLI
gemini mcp add daelim uv run --directory <경로> python -m app.server
```

### 설정 파일로 연결

대부분의 도구가 아래 형식을 씁니다.

```json
{
  "mcpServers": {
    "daelim": {
      "command": "uv",
      "args": ["run", "--directory", "<경로>", "python", "-m", "app.server"]
    }
  }
}
```

VS Code는 최상위 키가 `mcpServers`가 아니라 `servers`입니다. 그대로 붙여 넣으면 서버가 인식되지 않습니다.

```json
{
  "servers": {
    "daelim": {
      "command": "uv",
      "args": ["run", "--directory", "<경로>", "python", "-m", "app.server"]
    }
  }
}
```

Codex는 JSON이 아니라 TOML을 씁니다.

```toml
[mcp_servers.daelim]
command = "uv"
args = ["run", "--directory", "<경로>", "python", "-m", "app.server"]
```

### 도구별 설정 파일 위치

| AI 도구 | 설정 파일 |
|---|---|
| Claude Code | `.mcp.json` (프로젝트) 또는 `~/.claude.json` (전역) |
| Claude Desktop | `claude_desktop_config.json` |
| Codex | `.codex/config.toml` (프로젝트) 또는 `~/.codex/config.toml` (전역) |
| Gemini CLI | `.gemini/settings.json` (프로젝트) 또는 `~/.gemini/settings.json` |
| Cursor | `.cursor/mcp.json` (프로젝트) 또는 `~/.cursor/mcp.json` (전역) |
| VS Code | `.vscode/mcp.json` (워크스페이스) |

> **확인 현황:** 파이썬 MCP 클라이언트로 서버에 직접 연결해 도구 4개, 프롬프트 5개, `instructions` 전달을 확인했습니다.
> 위의 도구별 설치 명령과 설정 파일 형식은 각 도구의 공식 형식을 따라 쓴 것이며, 도구마다 실제 연결은 아직 확인하지 않았습니다.

> **이름이 겹칠 수 있습니다.** 도구 이름이 `mcp_daelim_*`입니다. 같은 이름의 다른 MCP 서버(예: 키오스크 서버)를 동시에 연결하면 충돌하니 하나만 연결하세요.

## llms.txt

설치 없이 주소만 알려 줘도 AI가 안내를 읽을 수 있어요. 웹 서버를 실행하면(`uv run uvicorn app.web:app`) 아래 주소가 열립니다.

| 주소 | 내용 |
|---|---|
| `/ai` | 위 3가지를 소개하는 화면 (주소 복사 버튼, MCP 연결 명령) |
| `/llms.txt` | 안내 카드와 홈페이지 안내 페이지의 목차 (표준 인덱스 형식) |
| `/llms/quick-reference.md` | AI가 지킬 규칙과 자주 하는 실수 |
| `/llms/search.md?q=키워드` | MCP 도구가 없는 AI를 위한 검색. 읽을 문서 목록을 돌려줍니다 |
| `/llms/<이름>.md` | 카드(`card-minor` 등), 홈페이지 안내 페이지(`page760` 등), 문서 id의 마크다운 원문 |

사용법: AI 채팅에 `http://<서버 주소>/llms.txt`를 알려 주고 "이 안내를 참고해 답해 줘"라고 요청하세요.
내용은 수집한 DB에서 만들기 때문에 `uv run python -m app.crawl`로 자료를 새로 받으면 함께 갱신됩니다.
모든 문서 첫머리에 비공식 안내, 출처 링크, 수집일이 들어 있습니다.

> `llms.txt`는 공식 표준이 아니라서 AI 도구가 알아서 읽어 가지는 않습니다. 사용자가 주소를 알려 주거나 도구의 문서 소스로 등록해야 합니다.

## LLM Quick Reference

`/llms/quick-reference.md`는 **AI가 주 독자인 한 페이지 규칙집**입니다. 상세 내용은 넣지 않고 `llms.txt`의 카드로 안내합니다.

- 작업 순서: 질문 종류 정하기 → 맞는 카드 찾기 → 행동(언제·어디서·무엇을·누구에게)으로 풀어 쓰기 → 실수 점검
- 반드시 지킬 것: 자료에 있는 내용만, 전화번호는 표 그대로, 자료에 없으면 모른다고 하고 담당 부서 안내, 개인정보 묻지 않기
- 자주 하는 실수: 다른 공고의 기간 섞기, 표 열 이름 놓치기, 대상 조건 거꾸로 읽기, 해당 없는 표의 숫자 쓰기 등 (학생 20명 테스트에서 실제로 나온 오류)

## 제공하는 도구와 프롬프트

서버는 연결될 때 AI에게 사용 규칙(`instructions`)을 함께 전달합니다.
출처 주소와 수집 시각을 함께 알려주기, 지난 일정은 묻지 않으면 말하지 않기, 개인 정보는 조회할 수 없으니 로그인 안내하기 같은 규칙입니다.

### 도구

| 도구 | 이런 질문에 AI가 부릅니다 |
|---|---|
| `mcp_daelim_search_info` | "휴학하려면 어떻게 해?", "장학금 신청은 어디서 해?" 같은 일반 질문. 가장 먼저 쓰입니다 |
| `mcp_daelim_get_document` | 검색 결과의 본문 전체가 필요할 때 (문서 id로 조회) |
| `mcp_daelim_get_schedule` | "개강 언제야?", "이번 달 일정" 같은 학사일정. 지금 진행 중인지 지났는지도 알려줍니다 |
| `mcp_daelim_get_contact` | "휴학 문의는 어디에 전화해?" 같은 부서 전화번호 |

검색 결과에 `login_required`가 `true`로 표시된 항목은 로그인이 필요한 서비스(성적, 시간표, 수강신청 내역 등)입니다. 서버는 로그인하지 않고, 어디서 확인하는지만 안내합니다.

### 프롬프트 (클라이언트가 지원할 때 선택해서 시작)

| 이름 | 내용 |
|---|---|
| `leave_guide` | 휴학 신청 방법, 서류, 기한, 신청할 수 없는 경우 |
| `return_guide` | 복학과 재입학 신청 기간과 방법 |
| `season_guide` | 계절학기 수강신청, 등록금, 시험 |
| `scholarship_guide` | 국가장학금, 근로장학, 교내장학금 신청과 지급 시기 |
| `schedule_check` | 키워드로 학사일정 찾기 (예: 개강) |

## 활용 예시

**신청 방법**
- "휴학하려면 어떻게 신청해? 서류랑 메뉴 위치 알려줘"
- "포털에서 장학금 신청은 어디서 해?"
- "등록금 분할납부는 어떻게 신청해?"

**기간과 마감**
- "1학기 복학 신청 기간이 언제야?"
- "2027년 1학기 국가장학금 신청은 언제까지야?"
- "동계 계절학기 성적 열람 기간 알려줘"

**부서와 장소**
- "휴학이나 복학 문의는 어디에 전화해?"
- "전산관 식당은 토요일에 해?"

**AI가 도구를 쓰지 않는 것 같을 때**는 "대림대 MCP를 사용해서 답해줘"처럼 명시적으로 요청하세요.

## 연결이 안 될 때

1. AI 도구의 MCP 설정 화면에서 `daelim` 서버가 **활성 상태**인지 확인하세요.
2. 설정 파일로 연결했다면 **최상위 키**가 도구에 맞는지 확인하세요. VS Code는 `servers`, 나머지는 `mcpServers`이고 Codex는 TOML입니다.
3. `<경로>`가 **절대 경로**이고 저장소 폴더가 맞는지 확인하세요.
4. 터미널에서 `uv --version`이 되는지, 저장소에서 `uv run python -m app.server`가 오류 없이 실행되는지 확인하세요.
5. 검색 결과가 비어 있으면 `uv run python -m app.crawl`로 자료를 먼저 수집했는지 확인하세요.

## 자료와 한계

| 자료 | 출처 | 비고 |
|---|---|---|
| 안내 페이지, 공지, 학사일정, 부서 전화번호 | 대림대학교 홈페이지 | 수집 시점 기준 |
| 학칙 | 대림대학교 홈페이지 규정집 | 조항 단위로 저장 |
| 식당 코너별 메뉴·가격 | 학교 안내와 Yammi 앱 화면 | 날짜별 식단은 학교 페이지에 없어 제공하지 않음 |
| 포털 메뉴 위치 | 학생포털 화면의 메뉴 이름 | 개인정보는 담지 않음 |

- **제공하지 않는 것:** 날짜별 식단, 카페 메뉴(네이버 플레이스 안내만), 개인 성적·신청 현황 같은 로그인 정보.
- **자료 갱신:** 수집은 사람이 `uv run python -m app.crawl`을 실행할 때만 일어납니다. 자동으로 갱신되지 않습니다.
- **자료끼리 다를 수 있습니다.** 예를 들어 휴학 서류는 안내 페이지와 학칙의 표현이 다릅니다. 이런 경우 답은 확인할 부서를 함께 알려주도록 했습니다.
- AI가 표를 읽다 틀릴 수 있습니다. 중요한 날짜와 서류는 출처 링크에서 다시 확인하세요.

## 웹 챗봇 실행

학교 FactChat API 키가 필요합니다. 키는 `.env` 파일에만 두고 저장소에 올리지 않습니다(`.gitignore`에 포함).

```bash
# .env
FACTCHAT_API_KEY=발급받은_키
# 선택: CLAUDE_MODEL, FACTCHAT_BASE_URL
```

```bash
uv run --env-file .env uvicorn app.web:app --port 8000
```

브라우저에서 `http://localhost:8000`을 엽니다. 키가 없거나 AI 연결이 실패하면 검색 결과만 보여줍니다.
챗봇은 위 MCP 서버를 같은 프로세스 안에서 불러 쓰며, 답변마다 사용한 토큰과 비교 기준을 함께 표시합니다.

## 개인정보

- 챗봇과 MCP 서버는 **포털에 로그인하지 않고** 비밀번호나 쿠키를 다루지 않습니다.
- 학번, 이름, 성적 같은 개인정보를 저장하지 않습니다.
- 웹 챗봇은 질문을 외부 AI(학교 FactChat의 Claude)로 보냅니다. **질문에 개인정보를 적지 마세요.**
