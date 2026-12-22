"""웹 서비스 소개 게시판의 MCP 서버.

Claude Code가 아래 기능(도구)을 호출하면, 이 프로그램이 게시판 웹사이트(web/)의
/api 주소로 요청을 보내 소개 글과 댓글을 읽고 쓴다. 웹사이트가 켜져 있어야 동작한다.

주의: 이 프로그램은 표준 출력을 Claude Code와의 통신에 쓴다. print()를 넣으면 통신이 깨진다.
"""

import os
from typing import Any

import httpx
from urllib.parse import quote
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

BOARD_URL = os.environ.get("BOARD_URL", "https://board-mcp-blush.vercel.app").rstrip("/")
COMMENT_AUTHOR = os.environ.get("BOARD_AUTHOR", "Claude")
POST_FIELDS = ("title", "author", "description", "github_url", "demo_url", "deploy_url")

mcp = MCPServer(
    "board",
    instructions=(
        "웹 서비스를 소개하는 게시판이다. 글 하나가 서비스 하나를 소개한다. "
        "소개 글에는 서비스 이름, 저자, 설명, 깃허브 링크, 데모 영상 링크, 배포 링크가 모두 있어야 한다. "
        "사용자가 말하지 않은 항목을 지어내지 말고 사용자에게 묻는다. "
        "글을 올릴 때 사용자가 정한 비밀번호가 있어야 그 글을 고치거나 지울 수 있다. 비밀번호를 지어내거나 짐작하지 않는다. "
        "누구나 보는 공개 사이트다. 글과 댓글을 올리거나 고치거나 지우기 전에 올릴 내용을 보여 주고 사용자의 확인을 받는다. "
        "글 번호를 모르면 먼저 list_posts로 목록을 본다. 수정과 삭제는 사용자가 요청한 글에만 한다."
    ),
)


def _call(method: str, path: str, **kwargs: Any) -> Any:
    """게시판 웹사이트에 요청 하나를 보내고 답을 돌려준다. 실패하면 이유를 한국어로 알린다."""
    try:
        res = httpx.request(method, f"{BOARD_URL}{path}", timeout=30, **kwargs)
    except httpx.ConnectError:
        raise ToolError(
            f"게시판 웹사이트({BOARD_URL})에 연결하지 못했습니다. "
            "인터넷 연결을 확인해 주세요. 이 PC의 게시판을 쓰는 중이면 web 폴더에서 `uv run web`으로 먼저 켜 주세요."
        ) from None
    except httpx.HTTPError as e:
        raise ToolError(f"게시판 웹사이트에 요청하다 실패했습니다: {e}") from None

    if res.is_success:
        return res.json()
    try:
        detail = res.json().get("detail")
    except ValueError:
        detail = res.text[:200]
    if isinstance(detail, list):  # 항목 검사에서 걸린 경우: 문제를 하나씩 이어 붙인다
        detail = " / ".join(
            d if isinstance(d, str) else f"{'.'.join(str(p) for p in d.get('loc', [])[1:])}: {d.get('msg')}"
            for d in detail
        )
    raise ToolError(f"게시판이 요청을 받아들이지 않았습니다 ({res.status_code}): {detail}")


def _password_header(password: str) -> dict:
    """비밀번호를 머리말에 실어 보낸다. 머리말에는 영어와 숫자만 실을 수 있어 한글 등은 %XX 꼴로 바꾼다."""
    return {"X-Post-Password": quote(password, safe="")}


@mcp.tool()
def list_posts(limit: int = 20, offset: int = 0) -> dict:
    """소개된 서비스 목록을 최신 글부터 보여 준다. 설명은 앞 120자(summary)만 들어 있다.

    Args:
        limit: 한 번에 가져올 글 수 (1~100).
        offset: 앞에서 건너뛸 글 수. 다음 쪽을 볼 때 쓴다.
    """
    return _call("GET", "/api/posts", params={"limit": limit, "offset": offset})


@mcp.tool()
def get_post(post_id: int) -> dict:
    """소개 글 하나의 모든 항목(서비스 이름, 저자, 설명, 링크 세 개)과 댓글을 읽는다.

    Args:
        post_id: 글 번호.
    """
    return _call("GET", f"/api/posts/{post_id}")


@mcp.tool()
def create_post(
    title: str, author: str, description: str, github_url: str, demo_url: str, deploy_url: str, password: str
) -> dict:
    """웹 서비스 하나를 소개하는 글을 올린다. 여섯 항목이 모두 있어야 한다. 올린 글(번호 포함)을 돌려준다.

    사용자가 말하지 않은 항목은 지어내지 말고 사용자에게 물은 뒤에 부른다. 비밀번호도 사용자가 정한다.

    Args:
        title: 서비스 이름 (200자 이하).
        author: 저자. 서비스를 만든 사람이나 팀의 이름 (50자 이하).
        description: 설명. 무엇을 하는 서비스인지, 어떻게 만들었는지 (10,000자 이하). 줄바꿈은 그대로 보인다.
        github_url: 깃허브 링크. https://github.com/아이디/저장소 꼴.
        demo_url: 데모 영상 링크. http(s) 주소. 유튜브 주소면 글 화면에서 바로 재생된다.
        deploy_url: 배포 링크. 서비스를 실제로 써 볼 수 있는 http(s) 주소.
        password: 글 비밀번호 (4자 이상). 나중에 이 글을 고치거나 지울 때 필요하다. 사용자가 정한 것만 넣는다.
    """
    return _call("POST", "/api/posts", json={
        "title": title, "author": author, "description": description,
        "github_url": github_url, "demo_url": demo_url, "deploy_url": deploy_url, "password": password,
    })


@mcp.tool()
def update_post(
    post_id: int,
    password: str,
    title: str | None = None,
    author: str | None = None,
    description: str | None = None,
    github_url: str | None = None,
    demo_url: str | None = None,
    deploy_url: str | None = None,
) -> dict:
    """소개 글을 고친다. 바꿀 항목만 넣으면 나머지는 지금 값 그대로 둔다. 글 비밀번호가 맞아야 고쳐진다.

    Args:
        post_id: 글 번호.
        password: 글을 올릴 때 정한 비밀번호. 모르면 짐작하지 말고 사용자에게 묻는다.
        title: 새 서비스 이름.
        author: 새 저자.
        description: 새 설명.
        github_url: 새 깃허브 링크.
        demo_url: 새 데모 영상 링크.
        deploy_url: 새 배포 링크.
    """
    changes = {
        "title": title, "author": author, "description": description,
        "github_url": github_url, "demo_url": demo_url, "deploy_url": deploy_url,
    }
    changes = {k: v for k, v in changes.items() if v is not None}
    if not changes:
        raise ToolError("바꿀 항목을 하나 이상 넣어 주세요.")
    current = _call("GET", f"/api/posts/{post_id}")
    body = {k: current.get(k, "") for k in POST_FIELDS} | changes
    return _call("PUT", f"/api/posts/{post_id}", json=body | {"password": password})


@mcp.tool()
def delete_post(post_id: int, password: str) -> dict:
    """소개 글을 지운다. 그 글의 댓글도 함께 지워지고 되돌릴 수 없다. 글 비밀번호가 맞아야 지워진다.

    Args:
        post_id: 글 번호.
        password: 글을 올릴 때 정한 비밀번호. 모르면 짐작하지 말고 사용자에게 묻는다.
    """
    return _call("DELETE", f"/api/posts/{post_id}", headers=_password_header(password))


@mcp.tool()
def add_comment(post_id: int, content: str, author: str = COMMENT_AUTHOR) -> dict:
    """소개 글에 댓글을 단다.

    Args:
        post_id: 댓글을 달 글의 번호.
        content: 댓글 내용 (2,000자 이하).
        author: 댓글 작성자 이름 (50자 이하). 사용자가 이름을 말하지 않으면 이 값을 넣지 않는다.
    """
    author = author.strip() or COMMENT_AUTHOR
    return _call("POST", f"/api/posts/{post_id}/comments", json={"content": content, "author": author})


@mcp.tool()
def delete_comment(comment_id: int, password: str) -> dict:
    """댓글 하나를 지운다. 되돌릴 수 없다. 댓글 번호는 get_post의 comments에서 본다.

    Args:
        comment_id: 댓글 번호.
        password: 그 댓글이 달린 글의 비밀번호. 글을 올린 사람만 댓글을 지울 수 있다.
    """
    return _call("DELETE", f"/api/comments/{comment_id}", headers=_password_header(password))


def main() -> None:
    mcp.run()  # 기본값인 stdio 방식: Claude Code가 이 프로그램을 직접 켜고 표준 입출력으로 대화한다
