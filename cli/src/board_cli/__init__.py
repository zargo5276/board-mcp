"""웹 서비스 소개 게시판을 터미널에서 쓰는 CLI.

게시판 웹사이트의 /api 주소로 요청을 보낸다. 항목 검사와 비밀번호 확인은 게시판이 한다.
사람도 쓰고, 터미널을 쓸 수 있는 AI 에이전트도 쓴다. 에이전트는 --json과 --yes를 붙여 쓴다.
"""

import argparse
import getpass
import json
import os
import subprocess
import sys
import webbrowser
from pathlib import Path
from urllib.parse import quote

import httpx

DEFAULT_URL = "https://board-mcp-blush.vercel.app"
# (명령의 옵션 이름, 게시판의 항목 이름, 화면에 보이는 이름)
FIELDS = [
    ("title", "title", "서비스 이름"),
    ("author", "author", "저자"),
    ("github", "github_url", "깃허브 링크"),
    ("deploy", "deploy_url", "배포 링크"),
    ("demo", "demo_url", "데모 영상 링크"),
    ("description", "description", "설명"),
]


class Fail(Exception):
    """사용자에게 한 줄로 알리고 끝낼 문제."""


def call(args, method: str, path: str, **kwargs):
    url = args.url.rstrip("/")
    try:
        res = httpx.request(method, url + path, timeout=30, **kwargs)
    except httpx.ConnectError:
        raise Fail(f"게시판({url})에 연결하지 못했습니다. 인터넷 연결과 주소를 확인해 주세요.") from None
    except httpx.HTTPError as e:
        raise Fail(f"게시판에 요청하다 실패했습니다: {e}") from None
    if res.is_success:
        return res.json()
    try:
        detail = res.json().get("detail")
    except ValueError:
        detail = res.text[:200]
    if isinstance(detail, list):
        detail = "\n  - " + "\n  - ".join(d if isinstance(d, str) else str(d.get("msg")) for d in detail)
    raise Fail(f"게시판이 받아들이지 않았습니다 ({res.status_code}): {detail}")


def out(args, data, text: str) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else text)


def interactive() -> bool:
    """사람이 터미널 앞에 있는지. 입력과 출력이 모두 터미널일 때만 그렇다고 본다.

    윈도우에서는 빈 입력(NUL)도 터미널로 보이므로 출력까지 함께 본다. 에이전트가 부르면 보통 출력이 터미널이 아니다.
    """
    return sys.stdin.isatty() and sys.stdout.isatty()


def password_of(args, prompt: str) -> str:
    """--password, 환경 변수 BOARD_PASSWORD, 직접 입력(화면에 보이지 않음) 차례로 찾는다."""
    value = args.password or os.environ.get("BOARD_PASSWORD")
    if value:
        return value
    if not interactive():
        raise Fail("글 비밀번호가 필요합니다. --password 옵션이나 환경 변수 BOARD_PASSWORD로 넣어 주세요.")
    return getpass.getpass(prompt)


def confirm(args, question: str) -> None:
    if args.yes:
        return
    if not interactive():
        raise Fail("확인이 필요한 명령입니다. 내용을 사용자에게 확인받은 뒤 --yes를 붙여 다시 실행하세요.")
    if input(f"{question} [y/N] ").strip().lower() not in ("y", "yes", "ㅛ"):
        raise Fail("그만두었습니다.")


def description_of(args) -> str | None:
    if args.description_file:
        if args.description_file == "-":
            return sys.stdin.read()
        return Path(args.description_file).read_text(encoding="utf-8")
    return args.description


def post_text(post: dict) -> str:
    lines = [
        f"[{post['id']}] {post['title']}",
        f"저자: {post['author']}    등록: {post['created_at'][:16]}",
        f"배포 링크: {post['deploy_url']}",
        f"깃허브 링크: {post['github_url']}",
        f"데모 영상 링크: {post['demo_url']}",
        "",
        post["description"],
    ]
    comments = post.get("comments") or []
    if comments:
        lines += ["", f"댓글 {len(comments)}개"]
        lines += [f"  ({c['id']}) {c['author']} {c['created_at'][:16]}: {c['content']}" for c in comments]
    return "\n".join(lines)


# ---------- 명령 ----------


def cmd_list(args):
    data = call(args, "GET", "/api/posts", params={"limit": args.limit, "offset": args.offset, "q": args.q})
    lines = [f"소개된 서비스 {data['total']}개" + (f" (검색: {args.q})" if args.q else "")]
    for p in data["posts"]:
        lines.append(f"[{p['id']}] {p['title']}  ({p['author']}, {p['created_at'][:10]}, 댓글 {p['comment_count']})")
        lines.append(f"     {p['deploy_url']}")
    out(args, data, "\n".join(lines))


def cmd_show(args):
    post = call(args, "GET", f"/api/posts/{args.id}")
    out(args, post, post_text(post))


def cmd_post(args):
    body = {key: getattr(args, opt) for opt, key, _ in FIELDS}
    body["description"] = description_of(args)
    missing = [f"--{opt} ({label})" for opt, key, label in FIELDS if not (body[key] or "").strip()]
    if missing:
        raise Fail(
            "빠진 항목이 있습니다. 여섯 항목이 모두 있어야 올라갑니다:\n  - " + "\n  - ".join(missing)
            + "\n데모 영상이 없으면 `board record <배포 링크>`로 녹화할 수 있습니다."
        )
    if not args.json:
        print("올릴 내용")
        for _, key, label in FIELDS:
            print(f"  {label}: {body[key]}")
    confirm(args, f"누구나 보는 게시판({args.url})에 이대로 올릴까요?")
    body["password"] = password_of(args, "글 비밀번호를 정해 주세요 (4자 이상, 고치거나 지울 때 필요): ")
    post = call(args, "POST", "/api/posts", json=body)
    out(args, post, f"올렸습니다: {args.url.rstrip('/')}/posts/{post['id']}")


def cmd_edit(args):
    changes = {key: getattr(args, opt) for opt, key, _ in FIELDS}
    changes["description"] = description_of(args)
    changes = {k: v for k, v in changes.items() if v is not None}
    if not changes:
        raise Fail("바꿀 항목을 하나 이상 넣어 주세요. 예: board edit 3 --deploy https://새-주소")
    changes["password"] = password_of(args, "이 글의 비밀번호: ")
    post = call(args, "PATCH", f"/api/posts/{args.id}", json=changes)
    out(args, post, f"고쳤습니다: {args.url.rstrip('/')}/posts/{post['id']}")


def cmd_delete(args):
    post = call(args, "GET", f"/api/posts/{args.id}")
    confirm(args, f"[{post['id']}] {post['title']} 글을 지울까요? 댓글도 함께 지워지고 되돌릴 수 없습니다.")
    password = password_of(args, "이 글의 비밀번호: ")
    data = call(args, "DELETE", f"/api/posts/{args.id}", headers={"X-Post-Password": quote(password, safe="")})
    out(args, data, f"지웠습니다: [{post['id']}] {post['title']}")


def cmd_comment(args):
    author = args.author or os.environ.get("BOARD_AUTHOR")
    if not author:
        raise Fail("댓글 작성자 이름이 필요합니다. --author 이름 또는 환경 변수 BOARD_AUTHOR로 넣어 주세요.")
    data = call(args, "POST", f"/api/posts/{args.id}/comments", json={"content": args.content, "author": author})
    out(args, data, f"댓글을 달았습니다 ({data['id']}번, 작성자 {author})")


def cmd_record(args):
    try:
        from . import record
    except ImportError:
        raise Fail(
            "녹화에는 playwright가 필요합니다. 이렇게 실행해 주세요:\n"
            '  uvx --from "git+https://github.com/zargo5276/board-mcp#subdirectory=cli" --with playwright board record <주소>'
        ) from None
    sys.argv = ["board record", args.target, "--out", args.out, "--mode", "auto" if args.auto else "user"]
    if args.seconds:
        sys.argv += ["--seconds", str(args.seconds)]
    record.main()


def cmd_upload_demo(args):
    file = Path(args.file)
    if not file.is_file():
        raise Fail(f"파일이 없습니다: {file}")
    repo = args.repo
    if not repo:
        try:
            repo = subprocess.run(["gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"],
                                  capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            raise Fail("어느 저장소에 올릴지 알 수 없습니다. --repo 아이디/저장소 로 알려 주세요. (gh가 설치돼 있어야 합니다)") from None
    confirm(args, f"{file.name}을 {repo} 저장소의 릴리스 '{args.tag}'에 올릴까요? 올리면 누구나 볼 수 있습니다.")
    exists = subprocess.run(["gh", "release", "view", args.tag, "--repo", repo], capture_output=True).returncode == 0
    command = (["gh", "release", "upload", args.tag, str(file), "--repo", repo, "--clobber"] if exists else
               ["gh", "release", "create", args.tag, str(file), "--repo", repo, "--title", "데모 영상", "--notes", "서비스 데모 영상"])
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode != 0:
        raise Fail(f"깃허브에 올리지 못했습니다: {done.stderr.strip()}")
    url = f"https://github.com/{repo}/releases/download/{args.tag}/{quote(file.name)}"
    out(args, {"demo_url": url}, f"올렸습니다. 데모 영상 링크로 이 주소를 쓰세요:\n{url}")


def cmd_open(args):
    url = args.url.rstrip("/") + (f"/posts/{args.id}" if args.id else "/")
    webbrowser.open(url)
    out(args, {"opened": url}, f"열었습니다: {url}")


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--url", default=os.environ.get("BOARD_URL", DEFAULT_URL), help=f"게시판 주소 (기본 {DEFAULT_URL})")
    common.add_argument("--json", action="store_true", help="결과를 JSON으로 출력 (에이전트용)")

    def fields(p, required_hint: str):
        for opt, _, label in FIELDS:
            p.add_argument(f"--{opt}", help=f"{label}{required_hint}")
        p.add_argument("--description-file", metavar="파일", help="설명을 파일에서 읽는다. -는 표준 입력")
        p.add_argument("--password", help="글 비밀번호. 넣지 않으면 BOARD_PASSWORD를 보고, 없으면 물어본다")

    ap = argparse.ArgumentParser(
        prog="board", description="웹 서비스 소개 게시판을 터미널에서 쓴다.",
        epilog="모든 명령 뒤에 --url <게시판 주소>와 --json을 붙일 수 있다. 예: board list --json",
    )
    sub = ap.add_subparsers(dest="command", required=True, metavar="명령")

    p = sub.add_parser("list", parents=[common], help="소개된 서비스 목록")
    p.add_argument("-q", default="", metavar="검색어", help="서비스 이름, 저자, 설명에서 찾는다")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--offset", type=int, default=0)
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("show", parents=[common], help="소개 글 하나와 댓글")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("post", parents=[common], help="소개 글 올리기 (여섯 항목과 글 비밀번호)")
    fields(p, "")
    p.add_argument("--yes", action="store_true", help="확인 질문을 건너뛴다. 사용자에게 이미 확인받았을 때만")
    p.set_defaults(func=cmd_post)

    p = sub.add_parser("edit", parents=[common], help="소개 글 고치기 (바꿀 항목만, 글 비밀번호 필요)")
    p.add_argument("id", type=int)
    fields(p, " (바꿀 때만)")
    p.set_defaults(func=cmd_edit)

    p = sub.add_parser("delete", parents=[common], help="소개 글 지우기 (글 비밀번호 필요)")
    p.add_argument("id", type=int)
    p.add_argument("--password")
    p.add_argument("--yes", action="store_true", help="확인 질문을 건너뛴다")
    p.set_defaults(func=cmd_delete)

    p = sub.add_parser("comment", parents=[common], help="댓글 달기")
    p.add_argument("id", type=int)
    p.add_argument("content")
    p.add_argument("--author", help="작성자. 넣지 않으면 환경 변수 BOARD_AUTHOR를 쓴다")
    p.set_defaults(func=cmd_comment)

    p = sub.add_parser("record", parents=[common], help="배포된 서비스를 녹화해 데모 영상 만들기")
    p.add_argument("target", metavar="주소")
    p.add_argument("-o", "--out", default="demo.webm")
    p.add_argument("--auto", action="store_true", help="창 없이 화면을 내렸다 올리며 녹화. 없으면 창을 띄워 사람이 써 보이는 동안 녹화")
    p.add_argument("--seconds", type=int)
    p.set_defaults(func=cmd_record)

    p = sub.add_parser("upload-demo", parents=[common], help="영상을 깃허브 릴리스에 올리고 데모 영상 링크 받기")
    p.add_argument("file")
    p.add_argument("--repo", help="아이디/저장소. 넣지 않으면 지금 폴더의 저장소")
    p.add_argument("--tag", default="demo-video")
    p.add_argument("--yes", action="store_true", help="확인 질문을 건너뛴다")
    p.set_defaults(func=cmd_upload_demo)

    p = sub.add_parser("open", parents=[common], help="게시판이나 글을 브라우저로 열기")
    p.add_argument("id", type=int, nargs="?")
    p.set_defaults(func=cmd_open)
    return ap


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    try:
        args.func(args)
    except Fail as e:
        print(f"오류: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n그만두었습니다.", file=sys.stderr)
        return 130
    return 0
