"""MCP 서버를 Claude Code와 같은 방식(.mcp.json의 명령)으로 켜서 기능을 차례로 불러 보는 시험.

쓰는 법: 웹사이트를 켠 뒤(web 폴더에서 `uv run web`) board_mcp 폴더에서 `uv run python smoke_test.py`
결과는 표준 오류가 아닌 화면에 한 줄씩 찍는다. 이 파일은 서버가 아니라 시험이라 print를 써도 된다.
"""

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters, stdio_client

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["board"]


def show(label: str, result) -> dict:
    text = result.content[0].text if result.content else ""
    status = "실패" if result.is_error else "성공"
    print(f"[{status}] {label}: {text[:160]}")
    try:
        return json.loads(text)
    except ValueError:
        return {}


async def main() -> int:
    params = StdioServerParameters(command=CONFIG["command"], args=CONFIG["args"], env=CONFIG.get("env"), cwd=ROOT)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = [t.name for t in (await session.list_tools()).tools]
            print("도구 목록:", ", ".join(tools))

            post = show("create_post", await session.call_tool(
                "create_post", {"title": "MCP 시험 글", "content": "MCP 서버가 올린 글입니다.\n둘째 줄."}))
            pid = post["id"]
            show("get_post", await session.call_tool("get_post", {"post_id": pid}))
            show("update_post", await session.call_tool(
                "update_post", {"post_id": pid, "title": "MCP 시험 글 (수정)", "content": "고친 본문"}))
            comment = show("add_comment", await session.call_tool(
                "add_comment", {"post_id": pid, "content": "MCP로 단 댓글", "author": "시험"}))
            blank = show("add_comment(빈 작성자)", await session.call_tool(
                "add_comment", {"post_id": pid, "content": "작성자를 비운 댓글", "author": ""}))
            assert blank.get("author") == "Claude", "빈 작성자는 기본 이름으로 바뀌어야 한다"
            show("list_posts", await session.call_tool("list_posts", {"limit": 3}))
            show("delete_comment", await session.call_tool("delete_comment", {"comment_id": comment["id"]}))
            show("delete_post", await session.call_tool("delete_post", {"post_id": pid}))

            # 일부러 틀리게: 없는 글, 빈 제목. 둘 다 '실패'로 나와야 맞다.
            gone = await session.call_tool("get_post", {"post_id": pid})
            show("get_post(지운 글)", gone)
            empty = await session.call_tool("create_post", {"title": "  ", "content": "본문"})
            show("create_post(빈 제목)", empty)
            ok = gone.is_error and empty.is_error
            print("결과:", "모두 예상대로" if ok else "예상과 다름")
            return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
