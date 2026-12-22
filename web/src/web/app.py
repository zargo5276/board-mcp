"""게시판 웹사이트.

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
from pydantic import BaseModel, Field, StringConstraints

from . import db

HERE = Path(__file__).resolve().parent
PAGE_SIZE = 10

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Author = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Body = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)]
CommentBody = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class PostIn(BaseModel):
    title: Title
    author: Author
    content: Body


class PostEdit(BaseModel):
    title: Title
    content: Body


class CommentIn(BaseModel):
    author: Author
    content: CommentBody


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init()
    yield


app = FastAPI(title="게시판", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
templates = Jinja2Templates(directory=HERE / "templates")


def _post_or_404(post_id: int) -> dict:
    post = db.get_post(post_id)
    if post is None:
        raise HTTPException(404, f"{post_id}번 글이 없습니다.")
    return post


# ---------- 프로그램용 주소 (JSON) ----------


@app.get("/api/posts")
def api_list_posts(limit: Annotated[int, Query(ge=1, le=100)] = 20, offset: Annotated[int, Query(ge=0)] = 0):
    return {"total": db.count_posts(), "posts": db.list_posts(limit, offset)}


@app.post("/api/posts", status_code=201)
def api_create_post(body: PostIn):
    return db.create_post(body.title, body.author, body.content)


@app.get("/api/posts/{post_id}")
def api_get_post(post_id: int):
    return _post_or_404(post_id)


@app.put("/api/posts/{post_id}")
def api_update_post(post_id: int, body: PostEdit):
    post = db.update_post(post_id, body.title, body.content)
    if post is None:
        raise HTTPException(404, f"{post_id}번 글이 없습니다.")
    return post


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
    return templates.TemplateResponse(request, "form.html", {"post": None, "error": None})


@app.post("/posts")
def submit_new(request: Request, title: Annotated[str, Form()] = "", author: Annotated[str, Form()] = "",
               content: Annotated[str, Form()] = ""):
    title, author, content = title.strip(), author.strip(), content.strip()
    if not (title and author and content):
        draft = {"title": title, "author": author, "content": content}
        return templates.TemplateResponse(
            request, "form.html",
            {"post": None, "draft": draft, "error": "제목, 작성자, 내용을 모두 적어 주세요."}, status_code=400,
        )
    post = db.create_post(title[:200], author[:50], content[:10000])
    return RedirectResponse(f"/posts/{post['id']}", status_code=303)


@app.get("/posts/{post_id}", response_class=HTMLResponse)
def page_detail(request: Request, post_id: int):
    return templates.TemplateResponse(request, "detail.html", {"post": _post_or_404(post_id), "error": None})


@app.get("/posts/{post_id}/edit", response_class=HTMLResponse)
def page_edit(request: Request, post_id: int):
    return templates.TemplateResponse(request, "form.html", {"post": _post_or_404(post_id), "error": None})


@app.post("/posts/{post_id}/edit")
def submit_edit(request: Request, post_id: int, title: Annotated[str, Form()] = "",
                content: Annotated[str, Form()] = ""):
    post = _post_or_404(post_id)
    title, content = title.strip(), content.strip()
    if not (title and content):
        post.update(title=title, content=content)
        return templates.TemplateResponse(
            request, "form.html", {"post": post, "error": "제목과 내용을 모두 적어 주세요."}, status_code=400
        )
    db.update_post(post_id, title[:200], content[:10000])
    return RedirectResponse(f"/posts/{post_id}", status_code=303)


@app.post("/posts/{post_id}/delete")
def submit_delete(post_id: int):
    db.delete_post(post_id)
    return RedirectResponse("/", status_code=303)


@app.post("/posts/{post_id}/comments")
def submit_comment(request: Request, post_id: int, author: Annotated[str, Form()] = "",
                   content: Annotated[str, Form()] = ""):
    post = _post_or_404(post_id)
    author, content = author.strip(), content.strip()
    if not (author and content):
        return templates.TemplateResponse(
            request, "detail.html", {"post": post, "error": "댓글의 작성자와 내용을 모두 적어 주세요."},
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
