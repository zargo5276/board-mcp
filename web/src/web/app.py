"""웹 서비스를 소개하는 게시판.

글 하나가 서비스 하나를 소개한다. 서비스 이름, 저자, 설명, 깃허브 링크, 데모 영상 링크, 배포 링크가 모두 있어야 올라간다.
글을 올릴 때 비밀번호를 정하고, 그 글을 고치거나 지울 때(그 글의 댓글을 지울 때도) 같은 비밀번호를 적어야 한다.

- 브라우저용 화면: /, /posts/new, /posts/{번호}, /posts/{번호}/edit
- 프로그램용 주소(JSON): /api/posts ... board_mcp가 이 주소로 요청을 보낸다.
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from urllib.parse import unquote

from fastapi import FastAPI, Form, Header, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, StringConstraints

from . import db
from .rules import clean_post, hash_password, password_error, verify_password, video_file, youtube_embed

HERE = Path(__file__).resolve().parent
PAGE_SIZE = 10

Author = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
CommentBody = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class PostIn(BaseModel):
    """빠진 항목도 일단 받아서 rules.clean_post가 항목 이름을 들어 알려 주게 한다."""

    title: str = ""
    author: str = ""
    description: str = ""
    github_url: str = ""
    demo_url: str = ""
    deploy_url: str = ""
    password: str = ""  # 올릴 때는 새로 정하는 비밀번호, 고칠 때는 올릴 때 정한 비밀번호


class CommentIn(BaseModel):
    author: Author
    content: CommentBody


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init()
    yield


app = FastAPI(title="웹 서비스 소개 게시판", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
templates = Jinja2Templates(directory=HERE / "templates")


def _site(request: Request) -> str:
    """이 게시판의 바깥 주소. 배포한 곳에서는 앞단이 알려 주는 https와 주소 이름을 쓴다."""
    if fixed := os.environ.get("BOARD_SITE_URL"):
        return fixed.rstrip("/")
    proto = request.headers.get("x-forwarded-proto", request.url.scheme).split(",")[0].strip()
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
    return f"{proto}://{host}"


def _text_file(name: str, request: Request) -> str:
    return (HERE / name).read_text(encoding="utf-8").replace("{site}", _site(request))


def _page(request: Request, name: str, context: dict, status_code: int = 200):
    """화면 하나를 그린다. 에이전트에 붙여 넣는 프롬프트를 모든 화면에서 쓸 수 있게 함께 넘긴다."""
    context = {"agent_prompt": _text_file("prompt.txt", request), **context}
    return templates.TemplateResponse(request, name, context, status_code=status_code)


def _post_or_404(post_id: int) -> dict:
    post = db.get_post(post_id)
    if post is None:
        raise HTTPException(404, f"{post_id}번 글이 없습니다.")
    return post


def _checked(body: PostIn, new_password: bool = False) -> dict:
    data, errors = clean_post(body.model_dump())
    if new_password and (problem := password_error(body.password)):
        errors.append(problem)
    if errors:
        raise HTTPException(422, errors)
    return data


WRONG_PASSWORD = "비밀번호가 맞지 않습니다. 글을 올릴 때 정한 비밀번호를 적어 주세요."


def _password_ok(post_id: int, password: str | None) -> bool:
    """비밀번호 없이 올라간 예전 글은 그대로 통과시킨다."""
    stored = db.get_password_hash(post_id)
    return stored is None or verify_password(password or "", stored)


def _from_header(value: str | None) -> str:
    """머리말(X-Post-Password)에 %XX 꼴로 실려 온 비밀번호를 원래 글자로 되돌린다."""
    return unquote(value or "")


def _require_password(post_id: int, password: str | None) -> None:
    if not _password_ok(post_id, password):
        raise HTTPException(403, WRONG_PASSWORD)


# ---------- 프로그램용 주소 (JSON) ----------


@app.get("/api/posts")
def api_list_posts(limit: Annotated[int, Query(ge=1, le=100)] = 20, offset: Annotated[int, Query(ge=0)] = 0):
    return {"total": db.count_posts(), "posts": db.list_posts(limit, offset)}


@app.post("/api/posts", status_code=201)
def api_create_post(body: PostIn):
    return db.create_post(_checked(body, new_password=True), hash_password(body.password))


@app.get("/api/posts/{post_id}")
def api_get_post(post_id: int):
    return _post_or_404(post_id)


@app.put("/api/posts/{post_id}")
def api_update_post(post_id: int, body: PostIn):
    _post_or_404(post_id)
    _require_password(post_id, body.password)
    return db.update_post(post_id, _checked(body))


@app.delete("/api/posts/{post_id}")
def api_delete_post(post_id: int, x_post_password: Annotated[str | None, Header()] = None):
    _post_or_404(post_id)
    _require_password(post_id, _from_header(x_post_password))
    if not db.delete_post(post_id):
        raise HTTPException(404, f"{post_id}번 글이 없습니다.")
    return {"deleted": post_id}


@app.post("/api/posts/{post_id}/comments", status_code=201)
def api_add_comment(post_id: int, body: CommentIn):
    comment = db.add_comment(post_id, body.author, body.content)
    if comment is None:
        raise HTTPException(404, f"{post_id}번 글이 없습니다.")
    return comment


@app.delete("/api/comments/{comment_id}")
def api_delete_comment(comment_id: int, x_post_password: Annotated[str | None, Header()] = None):
    """댓글은 그 댓글이 달린 글의 비밀번호로 지운다."""
    post_id = db.comment_post_id(comment_id)
    if post_id is None:
        raise HTTPException(404, f"{comment_id}번 댓글이 없습니다.")
    _require_password(post_id, _from_header(x_post_password))
    db.delete_comment(comment_id)
    return {"deleted": comment_id}


# ---------- 에이전트용 안내 ----------


@app.get("/llms.txt", response_class=PlainTextResponse)
def llms_txt(request: Request):
    """AI 에이전트가 읽는 사용 설명서. 항목 규칙, 글을 올리는 차례, 데모 영상을 만드는 법."""
    return PlainTextResponse(_text_file("llms.txt", request), media_type="text/plain; charset=utf-8")


@app.get("/prompt.txt", response_class=PlainTextResponse)
def prompt_txt(request: Request):
    """사람이 코딩 에이전트에 붙여 넣는 글. 화면의 "프롬프트 복사" 버튼과 같은 내용이다."""
    return PlainTextResponse(_text_file("prompt.txt", request), media_type="text/plain; charset=utf-8")


# ---------- 브라우저용 화면 ----------

PostForm = Annotated[str, Form()]


@app.get("/", response_class=HTMLResponse)
def page_list(request: Request, page: Annotated[int, Query(ge=1)] = 1):
    total = db.count_posts()
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(page, pages)
    posts = db.list_posts(PAGE_SIZE, (page - 1) * PAGE_SIZE)
    return _page(request, "list.html", {"posts": posts, "total": total, "page": page, "pages": pages})


@app.get("/posts/new", response_class=HTMLResponse)
def page_new(request: Request):
    return _page(request, "form.html", {"post": None, "values": {}, "errors": []})


@app.post("/posts")
def submit_new(request: Request, title: PostForm = "", author: PostForm = "", description: PostForm = "",
               github_url: PostForm = "", demo_url: PostForm = "", deploy_url: PostForm = "",
               password: PostForm = ""):
    data, errors = clean_post(dict(title=title, author=author, description=description, github_url=github_url,
                                   demo_url=demo_url, deploy_url=deploy_url))
    if problem := password_error(password):
        errors.append(problem)
    if errors:
        return _page(request, "form.html", {"post": None, "values": data, "errors": errors}, 400)
    post = db.create_post(data, hash_password(password))
    return RedirectResponse(f"/posts/{post['id']}", status_code=303)


def _detail(request: Request, post: dict, auth_error: str | None = None, status_code: int = 200):
    return templates.TemplateResponse(
        request, "detail.html",
        {"post": post, "embed": youtube_embed(post["demo_url"]), "video": video_file(post["demo_url"]),
         "error": None, "auth_error": auth_error},
        status_code=status_code,
    )


@app.get("/posts/{post_id}", response_class=HTMLResponse)
def page_detail(request: Request, post_id: int):
    return _detail(request, _post_or_404(post_id))


@app.get("/posts/{post_id}/edit", response_class=HTMLResponse)
def page_edit(request: Request, post_id: int):
    post = _post_or_404(post_id)
    return _page(request, "form.html", {"post": post, "values": post, "errors": []})


@app.post("/posts/{post_id}/edit")
def submit_edit(request: Request, post_id: int, title: PostForm = "", author: PostForm = "",
                description: PostForm = "", github_url: PostForm = "", demo_url: PostForm = "",
                deploy_url: PostForm = "", password: PostForm = ""):
    post = _post_or_404(post_id)
    data, errors = clean_post(dict(title=title, author=author, description=description, github_url=github_url,
                                   demo_url=demo_url, deploy_url=deploy_url))
    if errors:
        return _page(request, "form.html", {"post": post, "values": data, "errors": errors}, 400)
    if not _password_ok(post_id, password):
        return _page(request, "form.html", {"post": post, "values": data, "errors": [WRONG_PASSWORD]}, 403)
    db.update_post(post_id, data)
    return RedirectResponse(f"/posts/{post_id}", status_code=303)


@app.post("/posts/{post_id}/delete")
def submit_delete(request: Request, post_id: int, password: PostForm = ""):
    post = _post_or_404(post_id)
    if not _password_ok(post_id, password):
        return _detail(request, post, WRONG_PASSWORD, 403)
    db.delete_post(post_id)
    return RedirectResponse("/", status_code=303)


@app.post("/posts/{post_id}/comments")
def submit_comment(request: Request, post_id: int, author: PostForm = "", content: PostForm = ""):
    post = _post_or_404(post_id)
    author, content = author.strip(), content.strip()
    if not (author and content):
        return templates.TemplateResponse(
            request, "detail.html",
            {"post": post, "embed": youtube_embed(post["demo_url"]), "video": video_file(post["demo_url"]),
             "error": "댓글의 작성자와 내용을 모두 적어 주세요."},
            status_code=400,
        )
    db.add_comment(post_id, author[:50], content[:2000])
    return RedirectResponse(f"/posts/{post_id}#comments", status_code=303)


@app.post("/comments/{comment_id}/delete")
def submit_comment_delete(request: Request, comment_id: int, password: PostForm = ""):
    post_id = db.comment_post_id(comment_id)
    if post_id is None:
        raise HTTPException(404, f"{comment_id}번 댓글이 없습니다.")
    if not _password_ok(post_id, password):
        return _detail(request, _post_or_404(post_id), WRONG_PASSWORD, 403)
    db.delete_comment(comment_id)
    return RedirectResponse(f"/posts/{post_id}#comments", status_code=303)
