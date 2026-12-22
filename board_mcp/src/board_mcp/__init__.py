"""게시판 MCP 서버.

Claude Code가 아래 기능(도구)을 호출하면, 이 프로그램이 게시판 웹사이트(web/)의
/api 주소로 요청을 보내 글과 댓글을 읽고 쓴다. 웹사이트가 켜져 있어야 동작한다.

주의: 이 프로그램은 표준 출력을 Claude Code와의 통신에 쓴다. print()를 넣으면 통신이 깨진다.
"""

import os
from typing import Any

import httpx
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

BOARD_URL = os.environ.get("BOARD_URL", "http://127.0.0.1:8000").rstrip("/")
DEFAULT_AUTHOR = os.environ.get("BOARD_AUTHOR", "Claude")

mcp = MCPServer(
    "board",
    instructions=(
        "게시판 웹사이트의 글과 댓글을 읽고 쓴다. "
        "글 번호를 모르면 먼저 list_posts로 목록을 본다. "
        "수정과 삭제는 되돌릴 수 없으니 사용자가 요청한 글에만 쓴다."
    ),
)


def _call(method: str, path: str, **kwargs: Any) -> Any:
    """게시판 웹사이트에 요청 하나를 보내고 답을 돌려준다. 실패하면 이유를 한국어로 알린다."""
    try:
        res = httpx.request(method, f"{BOARD_URL}{path}", timeout=10, **kwargs)
    except httpx.ConnectError:
        raise ToolError(
            f"게시판 웹사이트({BOARD_URL})에 연결하지 못했습니다. "
            "web 폴더에서 `uv run web`으로 웹사이트를 먼저 켜 주세요."
        ) from None
    except httpx.HTTPError as e:
        raise ToolError(f"게시판 웹사이트에 요청하다 실패했습니다: {e}") from None

    if res.is_success:
        return res.json()
    try:
        detail = res.json().get("detail")
    except ValueError:
        detail = res.text[:200]
    if isinstance(detail, list):  # 입력값 검사에서 걸린 경우
        detail = "; ".join(f"{'.'.join(str(p) for p in d.get('loc', [])[1:])}: {d.get('msg')}" for d in detail)
    raise ToolError(f"게시판이 요청을 받아들이지 않았습니다 ({res.status_code}): {detail}")


@mcp.tool()
def list_posts(limit: int = 20, offset: int = 0) -> dict:
    """게시판의 글 목록을 최신 글부터 보여 준다. 글의 본문은 들어 있지 않다.

    Args:
        limit: 한 번에 가져올 글 수 (1~100).
        offset: 앞에서 건너뛸 글 수. 다음 쪽을 볼 때 쓴다.
    """
    return _call("GET", "/api/posts", params={"limit": limit, "offset": offset})


@mcp.tool()
def get_post(post_id: int) -> dict:
    """글 하나의 제목, 작성자, 본문과 그 글에 달린 댓글을 모두 읽는다.

    Args:
        post_id: 글 번호.
    """
    return _call("GET", f"/api/posts/{post_id}")


@mcp.tool()
def create_post(title: str, content: str, author: str = DEFAULT_AUTHOR) -> dict:
    """게시판에 새 글을 올린다. 올린 글(번호 포함)을 돌려준다.

    Args:
        title: 제목 (200자 이하).
        content: 본문 (10,000자 이하). 줄바꿈은 그대로 보인다.
        author: 작성자 이름 (50자 이하). 사용자가 이름을 말하지 않으면 이 값을 넣지 않는다.
    """
    author = author.strip() or DEFAULT_AUTHOR
    return _call("POST", "/api/posts", json={"title": title, "content": content, "author": author})


@mcp.tool()
def update_post(post_id: int, title: str, content: str) -> dict:
    """글의 제목과 본문을 새 내용으로 바꾼다. 작성자는 바뀌지 않는다.

    한쪽만 고치려면 먼저 get_post로 지금 내용을 읽고, 바꾸지 않는 쪽은 그대로 넣는다.

    Args:
        post_id: 글 번호.
        title: 새 제목.
        content: 새 본문.
    """
    return _call("PUT", f"/api/posts/{post_id}", json={"title": title, "content": content})


@mcp.tool()
def delete_post(post_id: int) -> dict:
    """글을 지운다. 그 글의 댓글도 함께 지워지고 되돌릴 수 없다.

    Args:
        post_id: 글 번호.
    """
    return _call("DELETE", f"/api/posts/{post_id}")


@mcp.tool()
def add_comment(post_id: int, content: str, author: str = DEFAULT_AUTHOR) -> dict:
    """글에 댓글을 단다.

    Args:
        post_id: 댓글을 달 글의 번호.
        content: 댓글 내용 (2,000자 이하).
        author: 작성자 이름 (50자 이하). 사용자가 이름을 말하지 않으면 이 값을 넣지 않는다.
    """
    author = author.strip() or DEFAULT_AUTHOR
    return _call("POST", f"/api/posts/{post_id}/comments", json={"content": content, "author": author})


@mcp.tool()
def delete_comment(comment_id: int) -> dict:
    """댓글 하나를 지운다. 되돌릴 수 없다. 댓글 번호는 get_post의 comments에서 본다.

    Args:
        comment_id: 댓글 번호.
    """
    return _call("DELETE", f"/api/comments/{comment_id}")


def main() -> None:
    mcp.run()  # 기본값인 stdio 방식: Claude Code가 이 프로그램을 직접 켜고 표준 입출력으로 대화한다
