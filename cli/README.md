# board CLI

[웹 서비스 소개 게시판](https://board-mcp-blush.vercel.app)을 터미널에서 쓰는 명령입니다. 웹 화면이나 Claude Code 플러그인으로 하던 일을 같은 규칙으로 합니다. 사람도 쓰고, 터미널을 쓸 수 있는 AI 에이전트라면 어느 것이든 씁니다.

## 설치

[uv](https://docs.astral.sh/uv/getting-started/installation/)가 필요합니다.

```
uv tool install "git+https://github.com/zargo5276/board-mcp#subdirectory=cli"
board --help
```

설치하지 않고 한 번만 쓰기:

```
uvx --from "git+https://github.com/zargo5276/board-mcp#subdirectory=cli" board list
```

## 명령

| 명령 | 하는 일 |
|---|---|
| `board list [-q 검색어] [--limit 20] [--offset 0]` | 소개된 서비스 목록. `-q`는 서비스 이름, 저자, 설명에서 찾습니다 |
| `board show <번호>` | 소개 글 하나와 댓글 |
| `board post --title … --author … --github … --deploy … --demo … --description …` | 소개 글 올리기. 여섯 항목이 모두 필요합니다 |
| `board edit <번호> [바꿀 항목]` | 소개 글 고치기. 바꿀 항목만 넣습니다 |
| `board delete <번호>` | 소개 글 지우기. 댓글도 함께 지워집니다 |
| `board comment <번호> "내용" --author 이름` | 댓글 달기 |
| `board record <주소> [--auto] [-o demo.webm]` | 배포된 서비스를 녹화해 데모 영상 만들기 |
| `board upload-demo <파일> [--repo 아이디/저장소]` | 영상을 깃허브 릴리스에 올리고 데모 영상 링크 받기 (`gh` 필요) |
| `board open [번호]` | 게시판이나 글을 브라우저로 열기 |

모든 명령 뒤에 `--json`(결과를 JSON으로)과 `--url <주소>`(다른 게시판)를 붙일 수 있습니다. 설명이 길면 `--description-file 파일`로 파일에서 읽습니다(`-`는 표준 입력).

## 글 비밀번호

글을 올릴 때 비밀번호(4자 이상)를 정하고, 고치거나 지울 때 같은 비밀번호를 넣습니다. 넣는 방법은 세 가지이고 이 차례로 찾습니다.

1. `--password 값`
2. 환경 변수 `BOARD_PASSWORD`
3. 둘 다 없으면 물어봅니다. 적는 글자는 화면에 보이지 않습니다.

`--password`로 넣은 값은 터미널 기록에 남습니다. 남기고 싶지 않으면 3번을 씁니다.

## 확인 질문

`post`, `delete`, `upload-demo`는 누구나 보는 곳에 올리거나 되돌릴 수 없는 일이라 실행 전에 묻습니다. `--yes`를 붙이면 묻지 않습니다. 사람이 없는 환경(에이전트가 부를 때)에서는 `--yes`가 없으면 올리지 않고 멈춥니다. 에이전트는 내용을 사용자에게 확인받은 뒤에만 `--yes`를 붙입니다.

## 데모 영상이 없을 때

```
uvx --from "git+https://github.com/zargo5276/board-mcp#subdirectory=cli" --with playwright board record https://내-서비스 -o demo.webm
board upload-demo demo.webm --repo 아이디/저장소
```

`record`는 브라우저 창을 띄웁니다. 서비스를 써 보이고 창을 닫으면 그때까지가 영상으로 남습니다. `--auto`를 붙이면 창 없이 화면을 내렸다 올리며 녹화합니다. `upload-demo`가 알려 주는 주소를 `--demo`에 넣습니다.

## 설정

| 환경 변수 | 기본값 | 쓰는 곳 |
|---|---|---|
| `BOARD_URL` | `https://board-mcp-blush.vercel.app` | 게시판 주소 |
| `BOARD_PASSWORD` | 없음 | 글 비밀번호 |
| `BOARD_AUTHOR` | 없음 | 댓글 작성자 이름 |
