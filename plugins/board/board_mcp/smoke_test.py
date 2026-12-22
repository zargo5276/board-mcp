"""MCP 서버를 Claude Code와 같은 방식(플러그인 .mcp.json의 명령)으로 켜서 기능을 차례로 불러 보는 시험.

쓰는 법: 웹사이트를 켠 뒤(web 폴더에서 `uv run web`) 이 폴더에서 `uv run python smoke_test.py`
시험용 글은 끝에 지운다. 이 파일은 서버가 아니라 시험이라 print를 써도 된다.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters, stdio_client

ROOT = Path(__file__).resolve().parent.parent  # 플러그인 폴더
# 플러그인의 .mcp.json을 그대로 읽는다. Claude Code가 채워 주는 두 값만 여기서 대신 채운다.
_text = (ROOT / ".mcp.json").read_text(encoding="utf-8")
_text = _text.replace("${CLAUDE_PLUGIN_ROOT}", ROOT.as_posix())
_text = _text.replace("${BOARD_URL:-http://127.0.0.1:8000}", os.environ.get("BOARD_URL", "http://127.0.0.1:8000"))
CONFIG = json.loads(_text)["mcpServers"]["board"]

SAMPLE = {
    "title": "MCP 시험 서비스 (예시)",
    "author": "시험",
    "description": "MCP 서버가 올린 소개 글입니다.\n둘째 줄.",
    "github_url": "https://github.com/example/example",
    "demo_url": "https://www.youtube.com/watch?v=abcdefghijk",
    "deploy_url": "https://example.com",
}
failures: list[str] = []


def show(label: str, result, expect_error: bool = False) -> dict:
    text = result.content[0].text if result.content else ""
    as_expected = result.is_error == expect_error
    if not as_expected:
        failures.append(label)
    mark = "예상대로" if as_expected else "예상과 다름"
    kind = "거절" if result.is_error else "성공"
    print(f"[{mark}] {label} -> {kind}: {text[:150]}")
    try:
        return json.loads(text)
    except ValueError:
        return {}


def check(label: str, ok: bool) -> None:
    if not ok:
        failures.append(label)
    print(f"[{'예상대로' if ok else '예상과 다름'}] {label}")


async def main() -> int:
    params = StdioServerParameters(command=CONFIG["command"], args=CONFIG["args"], env=CONFIG.get("env"), cwd=ROOT)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            call = session.call_tool
            print("도구 목록:", ", ".join(t.name for t in (await session.list_tools()).tools))

            post = show("create_post", await call("create_post", SAMPLE))
            pid = post["id"]
            got = show("get_post", await call("get_post", {"post_id": pid}))
            check("올린 여섯 항목이 그대로 읽힌다", all(got.get(k) == v for k, v in SAMPLE.items()))

            edited = show("update_post(배포 링크만)", await call(
                "update_post", {"post_id": pid, "deploy_url": "https://example.org"}))
            check("배포 링크만 바뀌고 나머지는 그대로다",
                  edited.get("deploy_url") == "https://example.org" and edited.get("github_url") == SAMPLE["github_url"]
                  and edited.get("description") == SAMPLE["description"])

            comment = show("add_comment", await call(
                "add_comment", {"post_id": pid, "content": "MCP로 단 댓글", "author": "시험"}))
            blank = show("add_comment(빈 작성자)", await call(
                "add_comment", {"post_id": pid, "content": "작성자를 비운 댓글", "author": ""}))
            check("빈 작성자는 기본 이름으로 바뀐다", blank.get("author") == "Claude")
            show("list_posts", await call("list_posts", {"limit": 3}))
            show("delete_comment", await call("delete_comment", {"comment_id": comment["id"]}))

            # 일부러 틀리게: 필수 항목이 비었거나 꼴이 틀리면 거절돼야 맞다.
            for key in ("title", "author", "description", "github_url", "demo_url", "deploy_url"):
                show(f"create_post({key} 비움)", await call("create_post", SAMPLE | {key: "  "}), expect_error=True)
            show("create_post(깃허브가 아닌 주소)", await call(
                "create_post", SAMPLE | {"github_url": "https://gitlab.com/a/b"}), expect_error=True)
            show("create_post(주소가 아닌 글자)", await call(
                "create_post", SAMPLE | {"demo_url": "영상은 나중에"}), expect_error=True)
            show("update_post(배포 링크를 비움)", await call(
                "update_post", {"post_id": pid, "deploy_url": ""}), expect_error=True)

            show("delete_post", await call("delete_post", {"post_id": pid}))
            show("get_post(지운 글)", await call("get_post", {"post_id": pid}), expect_error=True)

    print("결과:", "모두 예상대로" if not failures else f"예상과 다른 것 {len(failures)}개: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
