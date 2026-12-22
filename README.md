# 웹 서비스 소개 게시판

웹 서비스를 소개하는 게시판입니다. 글 하나가 서비스 하나를 소개합니다. 백엔드 API 하나를 웹 화면, 휴대폰 앱, Claude Code 플러그인(MCP), 터미널 명령(CLI), 그 밖의 AI 에이전트가 함께 씁니다.

게시판: https://board-mcp-blush.vercel.app · API 문서: https://board-mcp-blush.vercel.app/api/docs

```
브라우저 ─────> frontend/ (리액트) ────────┐
휴대폰 ───────> mobile/ (Expo 앱) ─────────┤
Claude Code ──> plugins/board/ (MCP+스킬) ─┼─> backend/ (FastAPI, /api) ─> Postgres 또는 SQLite
터미널 ───────> cli/ (board 명령) ─────────┤
다른 에이전트 ─> /llms.txt 를 읽고 ─────────┘
```

| 폴더 | 무엇인가 | 기술 |
|---|---|---|
| `backend/` | 백엔드 API. 글과 댓글을 저장하고, 항목과 비밀번호를 검사합니다. 화면은 그리지 않습니다. AI 에이전트용 안내(`/llms.txt`, `/prompt.txt`)도 내놓습니다. | Python, FastAPI, uv. 저장은 PC에서 SQLite, 배포한 곳에서 Postgres |
| `frontend/` | 웹 화면. 목록과 검색, 글 읽기, 쓰기, 수정, 삭제, 댓글, 프롬프트 복사 버튼. | 리액트, 타입스크립트, Vite, React Router |
| `mobile/` | 휴대폰 앱. 웹 화면과 같은 기능. | Expo(리액트 네이티브), Expo Router |
| `plugins/board/` | Claude Code 플러그인 `board`. MCP 서버(`board_mcp/`)와 게시판 쓰는 법을 알려 주는 스킬(`skills/board-guide/`). | Python, uv, 공식 MCP SDK 2.x |
| `cli/` | 터미널 명령 `board`. 쓰는 법은 `cli/README.md`. | Python, uv |
| `tests/` | 웹 화면을 브라우저로, 앱을 가상 휴대폰으로 실제로 눌러 보는 시험. | Playwright, Orca 에뮬레이터 |
| `보고서/` | 만든 과정과 시험 화면을 정리한 보고서. 내려받아 브라우저로 엽니다. 프론트와 백엔드를 나누기 전의 판을 기준으로 썼습니다. | |

화면을 서버가 그리던 이전 판(FastAPI와 jinja2)은 [`v0.4.0-jinja`](https://github.com/zargo5276/board-mcp/tree/v0.4.0-jinja) 이름표에 남아 있습니다.

## API

화면과 도구는 모두 아래 주소만 씁니다. 그래서 어느 길로 오든 같은 글이 거절되고 같은 글이 올라갑니다. 검사 규칙은 `backend/src/board_api/rules.py` 한 곳에 있습니다.

| 방법과 주소 | 하는 일 | 비밀번호 |
|---|---|---|
| `GET /api` | 판 번호와 주소 목록 | |
| `GET /api/rules` | 항목과 비밀번호의 규칙(글자 수 한도 등) | |
| `GET /api/posts?limit=&offset=&q=` | 글 목록. 최신순. `q`는 서비스 이름, 저자, 설명에서 찾는 검색어 | |
| `POST /api/posts` | 글 올리기. 여섯 항목과 새 비밀번호 | 새로 정함 |
| `GET /api/posts/{id}` | 글 하나와 댓글 | |
| `PATCH /api/posts/{id}` | 글의 일부만 바꾸기 | 본문의 `password` |
| `PUT /api/posts/{id}` | 글 전체 바꾸기 | 본문의 `password` |
| `DELETE /api/posts/{id}` | 글 지우기. 댓글도 함께 | 머리말 `X-Post-Password` |
| `POST /api/posts/{id}/comments` | 댓글 달기. 누구나 | |
| `DELETE /api/comments/{id}` | 댓글 지우기 | 머리말 `X-Post-Password` (그 댓글이 달린 글의 것) |
| `GET /llms.txt`, `GET /prompt.txt` | AI 에이전트용 안내문, 에이전트에 붙여 넣는 글 | |

- 본문은 JSON입니다. 로그인과 쿠키는 없고, 글마다 정한 비밀번호로만 확인합니다.
- 거절은 `{"detail": …}` 꼴로 답합니다. 422(항목이 빠졌거나 꼴이 틀림)는 `detail`이 한국어 문장 목록이라 화면이 그대로 보여 줍니다. 403은 비밀번호가 틀림, 404는 없는 글이나 댓글입니다.
- 글 응답의 `demo_embed`는 데모 영상을 화면에 바로 틀 수 있을 때의 방법입니다(`{"kind": "youtube" | "file", "url": …}`). 웹과 앱이 같은 판단을 쓰게 하려고 백엔드가 정해 줍니다.
- 머리말에는 영어와 숫자만 실을 수 있어서 `X-Post-Password`의 값은 URL 인코딩(%XX)해서 넣습니다.
- 주소마다의 자세한 꼴과 써 보는 화면은 `/api/docs`, 기계가 읽는 명세는 `/api/openapi.json`에 있습니다.

### 소개 글의 항목

여섯 항목이 모두 있어야 올라갑니다.

| 항목 | 이름 | 조건 |
|---|---|---|
| 서비스 이름 | `title` | 200자 이하 |
| 저자 | `author` | 50자 이하 |
| 설명 | `description` | 10,000자 이하 |
| 깃허브 링크 | `github_url` | `https://github.com/아이디/저장소` 꼴 |
| 데모 영상 링크 | `demo_url` | `http(s)://` 주소. 유튜브 주소와 `.mp4`, `.webm` 주소는 글 화면에서 바로 재생 |
| 배포 링크 | `deploy_url` | `http(s)://` 주소 |

글을 올릴 때 **글 비밀번호**(`password`, 4자 이상)를 함께 정합니다. 그 글을 고치거나 지울 때, 그 글의 댓글을 지울 때 같은 비밀번호가 필요합니다. 비밀번호는 되돌릴 수 없게 바꿔(scrypt) 저장하므로 잊으면 찾을 수 없습니다.

## PC에서 켜기

필요한 것: [uv](https://docs.astral.sh/uv/), [Node.js](https://nodejs.org/). 파이썬 3.13은 uv가 알아서 준비합니다.

```
git clone https://github.com/zargo5276/board-mcp
cd board-mcp/backend
uv run board-api
```

백엔드가 http://127.0.0.1:8000 에서 켜집니다. 글은 `backend/board.db`(SQLite)에 저장됩니다. 다른 터미널에서 웹 화면을 켭니다.

```
cd board-mcp/frontend
npm install
npm run dev
```

브라우저에서 http://localhost:5173 을 엽니다. 개발 서버가 `/api`, `/llms.txt`, `/prompt.txt` 요청을 백엔드로 넘깁니다. 백엔드가 다른 주소에 있으면 환경 변수 `BOARD_API`에 그 주소를 넣고 켭니다.

휴대폰 앱을 가상 휴대폰에서 켜는 법은 `mobile/README.md`에 있습니다.

## 배포

웹 화면과 백엔드는 Vercel의 프로젝트 하나에 함께 올라갑니다(Vercel Services). `vercel.json`이 `/api`, `/llms.txt`, `/prompt.txt`는 백엔드로, 나머지 주소는 웹 화면으로 보냅니다. 글은 Neon Postgres에 저장됩니다. Vercel의 서버는 파일을 남겨 둘 수 없어서 SQLite 파일을 쓸 수 없기 때문입니다.

```
vercel link
vercel integration add neon
vercel deploy --prod
```

환경 변수 `DATABASE_URL`이 있으면 Postgres에, 없으면 SQLite에 저장합니다(`backend/src/board_api/db.py`).

## Claude Code 플러그인 (MCP)

Claude Code 안에서:

```
/plugin marketplace add zargo5276/board-mcp
/plugin install board@board-mcp
```

설치한 뒤 Claude Code를 다시 시작하고 `/mcp`에서 `board` 서버가 연결됐는지 봅니다. 스킬은 `board:board-guide`라는 이름으로 보입니다. 그다음 말로 시킵니다.

- "게시판에 내 서비스 올려 줘"
- "게시판에서 할 일 관리 서비스 찾아 줘"
- "3번 글의 배포 링크를 ○○로 바꿔 줘"

빠진 항목이 있으면 Claude가 지어내지 않고 되묻습니다. 누구나 보는 사이트이므로 올리기 전에 내용을 보여 주고 확인과 글 비밀번호를 받습니다.

| MCP 도구 | 하는 일 | 부르는 API |
|---|---|---|
| `list_posts` | 소개된 서비스 목록과 검색 (설명은 앞 120자) | `GET /api/posts` |
| `get_post` | 소개 글 하나의 모든 항목과 댓글 | `GET /api/posts/{id}` |
| `create_post` | 소개 글 올리기 (여섯 항목과 글 비밀번호) | `POST /api/posts` |
| `update_post` | 소개 글 고치기 (글 비밀번호. 바꿀 항목만 넣는다) | `PATCH /api/posts/{id}` |
| `delete_post` | 소개 글 지우기 (글 비밀번호. 댓글도 함께) | `DELETE /api/posts/{id}` |
| `add_comment` | 댓글 달기 | `POST /api/posts/{id}/comments` |
| `delete_comment` | 댓글 지우기 (그 댓글이 달린 글의 비밀번호) | `DELETE /api/comments/{id}` |

플러그인은 기본으로 배포된 게시판에 글을 씁니다. PC에서 켠 백엔드를 쓰려면 Claude Code를 시작하기 전에 환경 변수 `BOARD_URL`에 그 주소(예: `http://127.0.0.1:8000`)를 넣습니다.

## CLI

```
uv tool install "git+https://github.com/zargo5276/board-mcp#subdirectory=cli"
board list
board list -q 할일
```

## 다른 에이전트 (llms.txt, 프롬프트 복사)

Claude Code가 아닌 에이전트(Codex, Cursor 등)에는 게시판 화면의 "프롬프트 복사" 버튼으로 복사한 글을 붙여 넣습니다. 에이전트는 게시판의 `/llms.txt`를 읽고 API로 글을 올립니다.

## 데모 영상이 없을 때

에이전트는 영상이 없다고 멈추지 않고 영상을 만듭니다. 배포된 서비스를 직접 녹화하거나(`--mode auto`), 브라우저 창을 띄워 사람이 써 보이는 동안 녹화합니다(`--mode user`, 창을 닫으면 끝).

```
uv run --with playwright python plugins/board/skills/board-guide/scripts/record_demo.py <배포 링크> --mode user --out demo.webm
```

녹화한 영상은 유튜브나 서비스 저장소의 깃허브 릴리스에 올리고 그 주소를 데모 영상 링크로 씁니다. 차례는 `/llms.txt`와 스킬에 적혀 있습니다.

## 시험

백엔드를 빈 저장 파일로 따로 켠 뒤 돌립니다. 시험이 만든 글은 끝에 지웁니다.

```
cd backend
BOARD_PORT=8012 BOARD_DB=시험.db uv run board-api
```

| 무엇을 | 어떻게 |
|---|---|
| MCP 서버의 도구 일곱 개 | `cd plugins/board/board_mcp` 뒤 `BOARD_URL=http://127.0.0.1:8012 uv run python smoke_test.py` |
| 웹 화면 | `BOARD_API=http://127.0.0.1:8012 npm run dev`로 켠 뒤 `uv run --no-project --with playwright python tests/e2e_web.py http://localhost:5173 <그림 폴더>` (Edge 필요) |
| 휴대폰 앱 | 가상 휴대폰에 앱을 띄운 뒤 `node tests/app_emulator.mjs <그림 폴더>` (`mobile/README.md` 참고) |
| 플러그인 파일의 꼴 | `claude plugin validate .`, `claude plugin validate plugins/board` |

플러그인을 고쳐 배포할 때는 `plugins/board/.claude-plugin/plugin.json`의 `version`을 올립니다.

## 설정

| 환경 변수 | 기본값 | 쓰는 곳 |
|---|---|---|
| `BOARD_PORT`, `BOARD_HOST` | `8000`, `127.0.0.1` | 백엔드가 열리는 주소 |
| `BOARD_DB` | `backend/board.db` | 글이 저장되는 SQLite 파일 |
| `DATABASE_URL` | 없음 | 있으면 SQLite 대신 이 Postgres 데이터베이스에 저장 |
| `BOARD_SITE_URL` | 요청에서 알아냄 | 안내문(`/llms.txt`)에 적히는 게시판 주소 |
| `BOARD_API` | `http://127.0.0.1:8000` | 웹 화면의 개발 서버가 요청을 넘기는 백엔드 주소 |
| `VITE_API_BASE` | 화면과 같은 주소 | 웹 화면을 빌드할 때 넣는, 다른 주소의 백엔드 |
| `EXPO_PUBLIC_API_URL` | `https://board-mcp-blush.vercel.app` | 휴대폰 앱이 찾아가는 백엔드 주소 |
| `BOARD_URL` | `https://board-mcp-blush.vercel.app` | MCP 서버와 CLI가 찾아가는 백엔드 주소 |
| `BOARD_AUTHOR` | `Claude` | MCP로 댓글을 달 때 이름을 말하지 않으면 쓰는 작성자 |

글꼴은 Pretendard(SIL OFL 1.1, `frontend/public/fonts/OFL-Pretendard.txt`)입니다.
