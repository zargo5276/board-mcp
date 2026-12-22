# 웹 서비스 소개 게시판 (MCP 방식)

웹 서비스를 소개하는 게시판과, Claude Code에서 그 게시판을 쓰게 해 주는 플러그인입니다. 글 하나가 서비스 하나를 소개합니다.

게시판: https://board-mcp-blush.vercel.app

- `web/`: 게시판 웹사이트 (FastAPI, jinja2. 저장은 PC에서는 SQLite, 배포한 곳에서는 Postgres). 소개 글 목록, 읽기, 쓰기, 수정, 삭제, 댓글. 로그인은 없고, 글마다 비밀번호를 정해 수정과 삭제를 막습니다. AI 에이전트용 안내(`/llms.txt`)와 에이전트에 붙여 넣는 프롬프트의 복사 버튼이 있습니다.
- `plugins/board/`: Claude Code 플러그인 `board`. 아래 둘을 한 번에 설치합니다.
  - `board_mcp/`: 게시판에 글을 읽고 쓰는 MCP 서버 (Python, uv, 공식 MCP SDK 2.x)
  - `skills/board-guide/`: Claude에게 게시판 쓰는 법을 알려 주는 스킬. 데모 영상을 녹화하는 `scripts/record_demo.py`가 함께 들어 있습니다.
- `cli/`: 게시판을 터미널에서 쓰는 명령 `board` (Python, uv). 목록, 읽기, 올리기, 고치기, 지우기, 댓글, 데모 영상 녹화. 쓰는 법은 `cli/README.md`에 있습니다.
- `.claude-plugin/marketplace.json`: 이 저장소를 플러그인 마켓플레이스로 만드는 목록 파일.
- `보고서/보고서.html`: 만든 과정, 쓰인 기술, 기능, 실제로 시험한 화면 15장을 정리한 보고서. 내려받아 브라우저로 엽니다. 플러그인 0.2.0 때의 기록이라 그 뒤에 더한 배포, 글 비밀번호, llms.txt는 들어 있지 않습니다.
- `tests/e2e_password.py`: 브라우저를 띄워 글 비밀번호와 프롬프트 복사 버튼을 눌러 보는 시험. `tests/e2e_browser.py`는 보고서의 화면을 찍던 0.2.0 때의 시험으로, 비밀번호가 생긴 지금은 그대로 돌지 않습니다.

```
브라우저 ──────────────────────────┐
                                   ├─> web/ (게시판 웹사이트) ─> 저장소 (Postgres 또는 SQLite)
Claude Code ─> board 플러그인 ─────┤
               (스킬 + MCP 서버)   │
터미널 ──────> board CLI ──────────┤
다른 에이전트 ─> /llms.txt 를 읽고 ─┘
                 /api 또는 CLI로
```

게시판 하나에 들어가는 길이 네 가지입니다.

| 방식 | 누가 쓰나 | 무엇으로 |
|---|---|---|
| MCP | Claude Code | 플러그인 `board` (MCP 서버와 스킬) |
| CLI | 사람, 터미널을 쓰는 에이전트 | `board` 명령 (`cli/`) |
| llms.txt | 웹을 읽을 수 있는 에이전트 | 게시판의 `/llms.txt`와 `/api` 주소 |
| 프롬프트 복사 | 사람이 에이전트에 붙여 넣기 | 화면의 "프롬프트 복사" 버튼, `/prompt.txt` |

MCP 서버와 CLI는 저장 파일을 직접 열지 않고 웹사이트의 `/api` 주소로 요청을 보냅니다. 그래서 항목 검사는 웹사이트 한 곳(`web/src/web/rules.py`)에서만 합니다.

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

플러그인은 기본으로 배포된 게시판(https://board-mcp-blush.vercel.app)에 글을 씁니다. 누구나 보는 사이트이므로 스킬이 올리기 전에 내용을 보여 주고 확인을 받게 되어 있습니다. 직접 켠 게시판을 쓰려면 Claude Code를 시작하기 전에 환경 변수 `BOARD_URL`에 그 주소(예: `http://127.0.0.1:8000`)를 넣습니다.

## CLI 설치

```
uv tool install "git+https://github.com/zargo5276/board-mcp#subdirectory=cli"
board list
```

## 게시판 웹사이트를 PC에서 켜기

```
git clone https://github.com/zargo5276/board-mcp
cd board-mcp/web
uv run web
```

브라우저에서 http://127.0.0.1:8000 을 엽니다. 글은 `web/board.db`(SQLite)에 저장됩니다.

## 배포

게시판은 Vercel에 올라가 있고 글은 Neon Postgres에 저장됩니다. Vercel의 서버는 파일을 남겨 둘 수 없어서 SQLite 파일을 쓸 수 없기 때문입니다. `web` 폴더를 프로젝트로 연결하고, Vercel 마켓플레이스에서 Neon을 붙인 뒤 배포합니다.

```
cd web
vercel link
vercel integration add neon
vercel deploy --prod
```

환경 변수 `DATABASE_URL`이 있으면 Postgres에, 없으면 SQLite에 저장합니다(`web/src/web/db.py`). `web/index.py`는 Vercel이 찾는 시작 파일입니다.

## 써 보기

Claude Code에 말로 시킵니다.

- "게시판에 내 서비스 올려 줘. 이름은 ○○, 저자는 ○○, 깃허브는 ○○, 배포 링크는 ○○, 데모 영상은 ○○, 설명은 ○○"
- "게시판에 소개된 서비스 목록 보여 줘"
- "3번 글의 배포 링크를 ○○로 바꿔 줘"

빠진 항목이 있으면 Claude가 지어내지 않고 되묻습니다. 올리기 전에는 내용을 보여 주고 확인과 글 비밀번호를 받습니다. 브라우저에서 새로 고치면 올라온 글이 보입니다.

Claude Code가 아닌 에이전트(Codex, Cursor 등)에는 게시판 화면의 "프롬프트 복사" 버튼으로 복사한 글을 붙여 넣습니다. 에이전트는 게시판의 `/llms.txt`를 읽고 같은 차례로 글을 올립니다.

## 데모 영상이 없을 때

에이전트는 영상이 없다고 멈추지 않고 영상을 만듭니다. 배포된 서비스를 직접 녹화하거나(`--mode auto`), 브라우저 창을 띄워 사람이 써 보이는 동안 녹화합니다(`--mode user`, 창을 닫으면 끝).

```
uv run --with playwright python plugins/board/skills/board-guide/scripts/record_demo.py <배포 링크> --mode user --out demo.webm
```

녹화한 영상은 유튜브나 서비스 저장소의 깃허브 릴리스에 올리고 그 주소를 데모 영상 링크로 씁니다. 차례는 `/llms.txt`와 스킬에 적혀 있습니다.

## 소개 글의 필수 항목

여섯 항목이 모두 있어야 올라갑니다. 브라우저에서 올리든 MCP로 올리든 같은 검사를 거칩니다.

| 항목 | 이름 | 조건 |
|---|---|---|
| 서비스 이름 | `title` | 200자 이하 |
| 저자 | `author` | 50자 이하 |
| 설명 | `description` | 10,000자 이하 |
| 깃허브 링크 | `github_url` | `https://github.com/아이디/저장소` 꼴 |
| 데모 영상 링크 | `demo_url` | `http(s)://` 주소. 유튜브 주소와 `.mp4`, `.webm` 주소는 글 화면에서 바로 재생 |
| 배포 링크 | `deploy_url` | `http(s)://` 주소 |

글을 올릴 때 **글 비밀번호**(`password`, 4자 이상)를 함께 정합니다. 그 글을 고치거나 지울 때, 그 글의 댓글을 지울 때 같은 비밀번호가 필요합니다. 비밀번호는 되돌릴 수 없게 바꿔(scrypt) 저장하므로 잊으면 찾을 수 없습니다.

## MCP 서버의 기능

| 이름 | 하는 일 |
|---|---|
| `list_posts` | 소개된 서비스 목록 (최신 글부터, 설명은 앞 120자) |
| `get_post` | 소개 글 하나의 모든 항목과 댓글 |
| `create_post` | 소개 글 올리기 (여섯 항목과 글 비밀번호 필요) |
| `update_post` | 소개 글 고치기 (글 비밀번호 필요. 바꿀 항목만 넣는다) |
| `delete_post` | 소개 글 지우기 (글 비밀번호 필요. 댓글도 함께) |
| `add_comment` | 댓글 달기 |
| `delete_comment` | 댓글 지우기 (그 댓글이 달린 글의 비밀번호 필요) |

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
| `BOARD_DB` | `web/board.db` | 글이 저장되는 SQLite 파일 |
| `DATABASE_URL` | 없음 | 있으면 SQLite 대신 이 Postgres 데이터베이스에 저장 |
| `BOARD_URL` | `https://board-mcp-blush.vercel.app` | MCP 서버가 찾아가는 웹사이트 주소 |
| `BOARD_AUTHOR` | `Claude` | MCP로 댓글을 달 때 이름을 말하지 않으면 쓰는 작성자 |

글꼴은 Pretendard(SIL OFL 1.1, `web/src/web/static/fonts/OFL-Pretendard.txt`)입니다.
