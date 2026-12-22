# 웹 서비스 소개 게시판 (MCP 방식)

웹 서비스를 소개하는 게시판과, Claude Code에서 그 게시판을 쓰게 해 주는 플러그인입니다. 글 하나가 서비스 하나를 소개합니다.

- `web/`: 게시판 웹사이트 (FastAPI > SQLite > jinja2). 소개 글 목록, 읽기, 쓰기, 수정, 삭제, 댓글. 로그인은 없습니다.
- `plugins/board/`: Claude Code 플러그인 `board`. 아래 둘을 한 번에 설치합니다.
  - `board_mcp/`: 게시판에 글을 읽고 쓰는 MCP 서버 (Python, uv, 공식 MCP SDK 2.x)
  - `skills/board-guide/`: Claude에게 게시판 쓰는 법을 알려 주는 스킬
- `.claude-plugin/marketplace.json`: 이 저장소를 플러그인 마켓플레이스로 만드는 목록 파일.
- `보고서/보고서.html`: 만든 과정, 쓰인 기술, 기능, 실제로 시험한 화면 15장을 정리한 보고서. 내려받아 브라우저로 엽니다.
- `tests/e2e_browser.py`: 브라우저를 띄워 게시판을 눌러 보는 시험.

```
브라우저 ──────────────────────────┐
                                   ├─> web/ (127.0.0.1:8000) ─> web/board.db
Claude Code ─> board 플러그인 ─────┘
               (스킬 + MCP 서버)
```

MCP 서버는 저장 파일을 직접 열지 않고 웹사이트의 `/api` 주소로 요청을 보냅니다. 그래서 **웹사이트가 켜져 있어야** MCP 서버가 동작하고, 항목 검사는 웹사이트 한 곳(`web/src/web/rules.py`)에서만 합니다.

## 플러그인 설치

필요한 것: [Claude Code](https://claude.com/claude-code), [uv](https://docs.astral.sh/uv/). 파이썬 3.13은 uv가 알아서 준비합니다.

Claude Code 안에서:

```
/plugin install board --marketplace zargo5276/board-mcp
```

위 한 줄이 듣지 않는 예전 버전에서는 두 줄로 나눠 입력합니다.

```
/plugin marketplace add zargo5276/board-mcp
/plugin install board@board-mcp
```

터미널에서 설치하려면:

```
claude plugin marketplace add zargo5276/board-mcp
claude plugin install board@board-mcp
```

설치한 뒤 Claude Code를 다시 시작하고 `/mcp`에서 `board` 서버가 연결됐는지 봅니다. 스킬은 `board:board-guide`라는 이름으로 보입니다.

게시판이 `http://127.0.0.1:8000`이 아닌 주소에 있으면 Claude Code를 시작하기 전에 환경 변수 `BOARD_URL`에 그 주소를 넣습니다.

## 게시판 웹사이트 켜기

```
git clone https://github.com/zargo5276/board-mcp
cd board-mcp/web
uv run web
```

브라우저에서 http://127.0.0.1:8000 을 엽니다.

## 써 보기

Claude Code에 말로 시킵니다.

- "게시판에 내 서비스 올려 줘. 이름은 ○○, 저자는 ○○, 깃허브는 ○○, 배포 링크는 ○○, 데모 영상은 ○○, 설명은 ○○"
- "게시판에 소개된 서비스 목록 보여 줘"
- "3번 글의 배포 링크를 ○○로 바꿔 줘"

빠진 항목이 있으면 Claude가 지어내지 않고 되묻습니다. 브라우저에서 새로 고치면 올라온 글이 보입니다.

## 소개 글의 필수 항목

여섯 항목이 모두 있어야 올라갑니다. 브라우저에서 올리든 MCP로 올리든 같은 검사를 거칩니다.

| 항목 | 이름 | 조건 |
|---|---|---|
| 서비스 이름 | `title` | 200자 이하 |
| 저자 | `author` | 50자 이하 |
| 설명 | `description` | 10,000자 이하 |
| 깃허브 링크 | `github_url` | `https://github.com/아이디/저장소` 꼴 |
| 데모 영상 링크 | `demo_url` | `http(s)://` 주소. 유튜브 주소면 글 화면에서 바로 재생 |
| 배포 링크 | `deploy_url` | `http(s)://` 주소 |

## MCP 서버의 기능

| 이름 | 하는 일 |
|---|---|
| `list_posts` | 소개된 서비스 목록 (최신 글부터, 설명은 앞 120자) |
| `get_post` | 소개 글 하나의 모든 항목과 댓글 |
| `create_post` | 소개 글 올리기 (여섯 항목 모두 필요) |
| `update_post` | 소개 글 고치기 (바꿀 항목만 넣는다) |
| `delete_post` | 소개 글 지우기 (댓글도 함께) |
| `add_comment` | 댓글 달기 |
| `delete_comment` | 댓글 지우기 |

## 고치면서 시험하기

플러그인을 설치하지 않고 이 폴더의 것을 바로 불러옵니다.

```
claude --plugin-dir plugins/board
```

MCP 서버만 따로 시험하려면 웹사이트를 켠 상태에서:

```
cd plugins/board/board_mcp
uv run python smoke_test.py
```

플러그인의 `.mcp.json`에 적힌 명령으로 MCP 서버를 켜고 기능을 차례로 불러 봅니다. 필수 항목을 하나씩 비운 글이 거절되는지도 봅니다. 시험용 글은 끝에 지웁니다.

브라우저로 눌러 보는 시험은 게시판을 빈 저장 파일로 따로 켠 뒤 돌립니다. Edge가 설치돼 있어야 하고, 걸음마다 화면을 그림으로 남깁니다. `after` 단계는 그 사이에 Claude Code로 글과 댓글을 하나씩 올린 뒤에 돌립니다.

```
uv run --no-project --with playwright python tests/e2e_browser.py http://127.0.0.1:8010 보고서/img people
```

파일의 꼴은 `claude plugin validate .`과 `claude plugin validate plugins/board`로 검사합니다. 플러그인을 고쳐 배포할 때는 `plugins/board/.claude-plugin/plugin.json`의 `version`을 올립니다.

## 설정

| 환경 변수 | 기본값 | 쓰는 곳 |
|---|---|---|
| `BOARD_PORT`, `BOARD_HOST` | `8000`, `127.0.0.1` | 웹사이트가 열리는 주소 |
| `BOARD_DB` | `web/board.db` | 글이 저장되는 파일 |
| `BOARD_URL` | `http://127.0.0.1:8000` | MCP 서버가 찾아가는 웹사이트 주소 |
| `BOARD_AUTHOR` | `Claude` | MCP로 댓글을 달 때 이름을 말하지 않으면 쓰는 작성자 |

글꼴은 Pretendard(SIL OFL 1.1, `web/src/web/static/fonts/OFL-Pretendard.txt`)입니다.
