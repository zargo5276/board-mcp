# 게시판 (MCP 방식)

게시판 웹사이트 하나와, Claude Code가 그 게시판에 글을 읽고 쓰게 해 주는 MCP 서버입니다.

- `web/`: 게시판 웹사이트 (FastAPI > SQLite > jinja2). 글 목록, 읽기, 쓰기, 수정, 삭제, 댓글. 로그인은 없습니다.
- `board_mcp/`: Claude Code가 게시판에 바로 글을 쓰게 해 주는 MCP 서버 (Python, uv, 공식 MCP SDK 2.x).
- `.mcp.json`: Claude Code가 이 폴더에서 시작할 때 `board_mcp`를 자동으로 켜도록 적어 둔 등록 파일.

```
브라우저 ─────────────┐
                      ├─> web/ (127.0.0.1:8000) ─> web/board.db
Claude Code ─> board_mcp ─┘
```

MCP 서버는 저장 파일을 직접 열지 않고 웹사이트의 `/api` 주소로 요청을 보냅니다. 그래서 **웹사이트가 켜져 있어야** MCP 서버가 동작합니다.

## 쓰는 법

필요한 것: [uv](https://docs.astral.sh/uv/). 파이썬 3.13은 uv가 알아서 준비합니다.

1. 웹사이트를 켭니다.

   ```
   cd web
   uv run web
   ```

   브라우저에서 http://127.0.0.1:8000 을 엽니다.

2. 다른 터미널에서, 이 폴더(`board`)에서 Claude Code를 시작합니다. `board` MCP 서버를 쓸지 물으면 승인합니다.

   ```
   claude
   ```

   `/mcp`를 입력해 `board`가 연결됐는지 봅니다.

3. Claude Code에 말로 시킵니다.

   - "게시판에 글 올려 줘. 제목은 ○○, 내용은 ○○"
   - "게시판 최근 글 목록 보여 줘"
   - "3번 글에 댓글 달아 줘"

   브라우저에서 새로 고치면 올라온 글이 보입니다.

## MCP 서버의 기능

| 이름 | 하는 일 |
|---|---|
| `list_posts` | 글 목록 (최신 글부터, 본문 제외) |
| `get_post` | 글 하나와 그 댓글 |
| `create_post` | 새 글 올리기 |
| `update_post` | 글의 제목과 본문 바꾸기 |
| `delete_post` | 글 지우기 (댓글도 함께) |
| `add_comment` | 댓글 달기 |
| `delete_comment` | 댓글 지우기 |

## 시험

웹사이트를 켠 상태에서:

```
cd board_mcp
uv run python smoke_test.py
```

`.mcp.json`에 적힌 명령으로 MCP 서버를 켜고 기능을 차례로 불러 봅니다. 시험용 글은 끝에 지웁니다.

## 설정

| 환경 변수 | 기본값 | 쓰는 곳 |
|---|---|---|
| `BOARD_PORT`, `BOARD_HOST` | `8000`, `127.0.0.1` | 웹사이트가 열리는 주소 |
| `BOARD_DB` | `web/board.db` | 글이 저장되는 파일 |
| `BOARD_URL` | `http://127.0.0.1:8000` | MCP 서버가 찾아가는 웹사이트 주소 (`.mcp.json`) |
| `BOARD_AUTHOR` | `Claude` | MCP로 올릴 때 이름을 말하지 않으면 쓰는 작성자 |

글꼴은 Pretendard(SIL OFL 1.1, `web/src/web/static/fonts/OFL-Pretendard.txt`)입니다.
