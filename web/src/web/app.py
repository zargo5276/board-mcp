"""웹 서비스를 소개하는 게시판.

글 하나가 서비스 하나를 소개한다. 서비스 이름, 저자, 설명, 깃허브 링크, 데모 영상 링크, 배포 링크가 모두 있어야 올라간다.

- 브라우저용 화면: /, /posts/new, /posts/{번호}, /posts/{번호}/edit
- 프로그램용 주소(JSON): /api/posts ... board_mcp가 이 주소로 요청을 보낸다.
"""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, StringConstraints

from . import db
from .rules import clean_post, youtube_embed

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


def _post_or_404(post_id: int) -> dict:
    post = db.get_post(post_id)
    if post is None:
        raise HTTPException(404, f"{post_id}번 글이 없습니다.")
    return post


def _checked(body: PostIn) -> dict:
    data, errors = clean_post(body.model_dump())
    if errors:
        raise HTTPException(422, errors)
    return data


# ---------- 프로그램용 주소 (JSON) ----------


@app.get("/api/posts")
def api_list_posts(limit: Annotated[int, Query(ge=1, le=100)] = 20, offset: Annotated[int, Query(ge=0)] = 0):
    return {"total": db.count_posts(), "posts": db.list_posts(limit, offset)}


@app.post("/api/posts", status_code=201)
def api_create_post(body: PostIn):
    return db.create_post(_checked(body))


@app.get("/api/posts/{post_id}")
def api_get_post(post_id: int):
    return _post_or_404(post_id)


@app.put("/api/posts/{post_id}")
def api_update_post(post_id: int, body: PostIn):
    _post_or_404(post_id)
    return db.update_post(post_id, _checked(body))


@app.delete("/api/posts/{post_id}")
def api_delete_post(post_id: int):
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
def api_delete_comment(comment_id: int):
    if db.delete_comment(comment_id) is None:
        raise HTTPException(404, f"{comment_id}번 댓글이 없습니다.")
    return {"deleted": comment_id}


# ---------- 브라우저용 화면 ----------

PostForm = Annotated[str, Form()]


@app.get("/", response_class=HTMLResponse)
def page_list(request: Request, page: Annotated[int, Query(ge=1)] = 1):
    total = db.count_posts()
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(page, pages)
    posts = db.list_posts(PAGE_SIZE, (page - 1) * PAGE_SIZE)
    return templates.TemplateResponse(
        request, "list.html", {"posts": posts, "total": total, "page": page, "pages": pages}
    )


@app.get("/posts/new", response_class=HTMLResponse)
def page_new(request: Request):
    return templates.TemplateResponse(request, "form.html", {"post": None, "values": {}, "errors": []})


@app.post("/posts")
def submit_new(request: Request, title: PostForm = "", author: PostForm = "", description: PostForm = "",
               github_url: PostForm = "", demo_url: PostForm = "", deploy_url: PostForm = ""):
    data, errors = clean_post(dict(title=title, author=author, description=description, github_url=github_url,
                                   demo_url=demo_url, deploy_url=deploy_url))
    if errors:
        return templates.TemplateResponse(
            request, "form.html", {"post": None, "values": data, "errors": errors}, status_code=400
        )
    post = db.create_post(data)
    return RedirectResponse(f"/posts/{post['id']}", status_code=303)


@app.get("/posts/{post_id}", response_class=HTMLResponse)
def page_detail(request: Request, post_id: int):
    post = _post_or_404(post_id)
    return templates.TemplateResponse(
        request, "detail.html", {"post": post, "embed": youtube_embed(post["demo_url"]), "error": None}
    )


@app.get("/posts/{post_id}/edit", response_class=HTMLResponse)
def page_edit(request: Request, post_id: int):
    post = _post_or_404(post_id)
    return templates.TemplateResponse(request, "form.html", {"post": post, "values": post, "errors": []})


@app.post("/posts/{post_id}/edit")
def submit_edit(request: Request, post_id: int, title: PostForm = "", author: PostForm = "",
                description: PostForm = "", github_url: PostForm = "", demo_url: PostForm = "",
                deploy_url: PostForm = ""):
    post = _post_or_404(post_id)
    data, errors = clean_post(dict(title=title, author=author, description=description, github_url=github_url,
                                   demo_url=demo_url, deploy_url=deploy_url))
    if errors:
        return templates.TemplateResponse(
            request, "form.html", {"post": post, "values": data, "errors": errors}, status_code=400
        )
    db.update_post(post_id, data)
    return RedirectResponse(f"/posts/{post_id}", status_code=303)


@app.post("/posts/{post_id}/delete")
def submit_delete(post_id: int):
    db.delete_post(post_id)
    return RedirectResponse("/", status_code=303)


@app.post("/posts/{post_id}/comments")
def submit_comment(request: Request, post_id: int, author: PostForm = "", content: PostForm = ""):
    post = _post_or_404(post_id)
    author, content = author.strip(), content.strip()
    if not (author and content):
        return templates.TemplateResponse(
            request, "detail.html",
            {"post": post, "embed": youtube_embed(post["demo_url"]),
             "error": "댓글의 작성자와 내용을 모두 적어 주세요."},
            status_code=400,
        )
    db.add_comment(post_id, author[:50], content[:2000])
    return RedirectResponse(f"/posts/{post_id}#comments", status_code=303)


@app.post("/comments/{comment_id}/delete")
def submit_comment_delete(comment_id: int):
    post_id = db.delete_comment(comment_id)
    if post_id is None:
        raise HTTPException(404, f"{comment_id}번 댓글이 없습니다.")
    return RedirectResponse(f"/posts/{post_id}#comments", status_code=303)
