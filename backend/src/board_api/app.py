"""웹 서비스 소개 게시판의 백엔드 API.

화면은 그리지 않는다. 웹 프론트(리액트), 휴대폰 앱, MCP 서버, CLI, 다른 에이전트가 모두 이 주소들로 같은 게시판을 쓴다.
글 하나가 서비스 하나를 소개한다. 여섯 항목(서비스 이름, 저자, 설명, 깃허브 링크, 데모 영상 링크, 배포 링크)이 모두 있어야
올라가고, 올릴 때 정한 비밀번호가 있어야 고치거나 지울 수 있다.

주소 목록과 써 볼 수 있는 화면은 /api/docs 에 있다.
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from urllib.parse import unquote

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field, StringConstraints

from . import db
from .rules import clean_post, demo_embed, describe, hash_password, password_error, verify_password

HERE = Path(__file__).resolve().parent
VERSION = "1.0.0"
WRONG_PASSWORD = "비밀번호가 맞지 않습니다. 글을 올릴 때 정한 비밀번호를 적어 주세요."

Author = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
CommentBody = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


# ---------- 주고받는 자료의 꼴 ----------


class PostIn(BaseModel):
    """새 글, 또는 글 전체를 바꿀 때 보내는 것. 빠진 항목도 일단 받아서 어느 항목이 왜 걸렸는지 한국어로 알려 준다."""

    title: str = Field("", description="서비스 이름. 200자 이하")
    author: str = Field("", description="서비스를 만든 사람이나 팀. 50자 이하")
    description: str = Field("", description="설명. 10,000자 이하. 줄바꿈은 그대로 보인다")
    github_url: str = Field("", description="https://github.com/아이디/저장소 꼴")
    demo_url: str = Field("", description="데모 영상의 http(s) 주소")
    deploy_url: str = Field("", description="서비스를 써 볼 수 있는 http(s) 주소")
    password: str = Field("", description="올릴 때는 새로 정하는 글 비밀번호(4자 이상), 고칠 때는 올릴 때 정한 비밀번호")


class PostPatch(BaseModel):
    """글의 일부만 바꿀 때 보내는 것. 넣은 항목만 바뀐다."""

    title: str | None = None
    author: str | None = None
    description: str | None = None
    github_url: str | None = None
    demo_url: str | None = None
    deploy_url: str | None = None
    password: str = Field("", description="글을 올릴 때 정한 비밀번호")


class CommentIn(BaseModel):
    author: Author
    content: CommentBody


class Embed(BaseModel):
    kind: str = Field(description="youtube 또는 file")
    url: str


class PostSummary(BaseModel):
    id: int
    title: str
    author: str
    summary: str = Field(description="설명의 앞 120자")
    github_url: str
    demo_url: str
    deploy_url: str
    created_at: str
    updated_at: str
    comment_count: int
    demo_embed: Embed | None = Field(description="데모 영상을 화면에 바로 틀 수 있을 때의 방법. 없으면 링크로만 보인다")


class PostList(BaseModel):
    total: int = Field(description="조건에 맞는 글의 전체 수")
    limit: int
    offset: int
    posts: list[PostSummary]


class Comment(BaseModel):
    id: int
    author: str
    content: str
    created_at: str


class Post(BaseModel):
    id: int
    title: str
    author: str
    description: str
    github_url: str
    demo_url: str
    deploy_url: str
    created_at: str
    updated_at: str
    has_password: bool = Field(description="비밀번호가 걸린 글인지. 비밀번호 자체는 어디에도 내보내지 않는다")
    demo_embed: Embed | None
    comments: list[Comment]


class CommentCreated(Comment):
    post_id: int


class Deleted(BaseModel):
    deleted: int


ERRORS = {
    403: {"description": "글 비밀번호가 틀림"},
    404: {"description": "없는 글이나 댓글"},
    422: {"description": "항목이 빠졌거나 꼴이 틀림. detail에 한국어 문장 목록이 들어 있다"},
}


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init()
    yield


app = FastAPI(
    title="웹 서비스 소개 게시판 API",
    version=VERSION,
    description=__doc__,
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)
# 로그인과 쿠키를 쓰지 않고 글마다 비밀번호로만 확인하므로, 어느 주소의 화면에서 불러도 되게 열어 둔다.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# ---------- 도우미 ----------


def _site(request: Request) -> str:
    """이 게시판의 바깥 주소. 배포한 곳에서는 앞단이 알려 주는 https와 주소 이름을 쓴다."""
    if fixed := os.environ.get("BOARD_SITE_URL"):
        return fixed.rstrip("/")
    proto = request.headers.get("x-forwarded-proto", request.url.scheme).split(",")[0].strip()
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
    return f"{proto}://{host}"


def _text_file(name: str, request: Request) -> str:
    return (HERE / name).read_text(encoding="utf-8").replace("{site}", _site(request))


def _shown(post: dict) -> dict:
    return post | {"demo_embed": demo_embed(post["demo_url"])}


def _post_or_404(post_id: int) -> dict:
    post = db.get_post(post_id)
    if post is None:
        raise HTTPException(404, f"{post_id}번 글이 없습니다.")
    return post


def _checked(values: dict, new_password: str | None = None) -> dict:
    data, errors = clean_post(values)
    if new_password is not None and (problem := password_error(new_password)):
        errors.append(problem)
    if errors:
        raise HTTPException(422, errors)
    return data


def _require_password(post_id: int, password: str | None) -> None:
    """비밀번호 없이 올라간 예전 글은 그대로 통과시킨다."""
    stored = db.get_password_hash(post_id)
    if stored is not None and not verify_password(password or "", stored):
        raise HTTPException(403, WRONG_PASSWORD)


def _from_header(value: str | None) -> str:
    """머리말(X-Post-Password)에 %XX 꼴로 실려 온 비밀번호를 원래 글자로 되돌린다."""
    return unquote(value or "")


PasswordHeader = Annotated[
    str | None,
    Header(alias="X-Post-Password", description="글 비밀번호. 영어와 숫자가 아닌 글자는 %XX 꼴(URL 인코딩)로 바꿔 넣는다"),
]


# ---------- 게시판 정보 ----------


@app.get("/api", tags=["게시판 정보"], summary="이 API가 무엇인지와 주소 목록")
def api_index(request: Request):
    site = _site(request)
    return {
        "name": "웹 서비스 소개 게시판",
        "version": VERSION,
        "docs": f"{site}/api/docs",
        "openapi": f"{site}/api/openapi.json",
        "llms_txt": f"{site}/llms.txt",
        "prompt": f"{site}/prompt.txt",
        "rules": f"{site}/api/rules",
        "posts": f"{site}/api/posts",
    }


@app.get("/api/rules", tags=["게시판 정보"], summary="글의 항목과 비밀번호 규칙")
def api_rules():
    """화면이 입력 칸을 만들 때 읽는다. 검사는 여기 적힌 규칙으로 서버가 한다."""
    return describe()


# ---------- 글 ----------


@app.get("/api/posts", response_model=PostList, tags=["글"], summary="글 목록 (최신순, 검색)")
def api_list_posts(
    limit: Annotated[int, Query(ge=1, le=100, description="한 번에 가져올 글 수")] = 20,
    offset: Annotated[int, Query(ge=0, description="앞에서 건너뛸 글 수")] = 0,
    q: Annotated[str, Query(max_length=100, description="검색어. 서비스 이름, 저자, 설명에서 찾는다")] = "",
):
    posts = [_shown(p) for p in db.list_posts(limit, offset, q)]
    return {"total": db.count_posts(q), "limit": limit, "offset": offset, "posts": posts}


@app.post("/api/posts", response_model=Post, status_code=201, tags=["글"], summary="글 올리기", responses={422: ERRORS[422]})
def api_create_post(body: PostIn):
    data = _checked(body.model_dump(), new_password=body.password)
    return _shown(db.create_post(data, hash_password(body.password)))


@app.get("/api/posts/{post_id}", response_model=Post, tags=["글"], summary="글 하나와 댓글", responses={404: ERRORS[404]})
def api_get_post(post_id: int):
    return _shown(_post_or_404(post_id))


@app.put("/api/posts/{post_id}", response_model=Post, tags=["글"], summary="글 전체 바꾸기", responses=ERRORS)
def api_replace_post(post_id: int, body: PostIn):
    _post_or_404(post_id)
    _require_password(post_id, body.password)
    return _shown(db.update_post(post_id, _checked(body.model_dump())))


@app.patch("/api/posts/{post_id}", response_model=Post, tags=["글"], summary="글의 일부만 바꾸기", responses=ERRORS)
def api_patch_post(post_id: int, body: PostPatch):
    current = _post_or_404(post_id)
    _require_password(post_id, body.password)
    changes = {k: v for k, v in body.model_dump(exclude={"password"}).items() if v is not None}
    if not changes:
        raise HTTPException(422, ["바꿀 항목을 하나 이상 넣어 주세요."])
    return _shown(db.update_post(post_id, _checked(current | changes)))


@app.delete("/api/posts/{post_id}", response_model=Deleted, tags=["글"], summary="글 지우기 (댓글도 함께)",
            responses={403: ERRORS[403], 404: ERRORS[404]})
def api_delete_post(post_id: int, x_post_password: PasswordHeader = None):
    _post_or_404(post_id)
    _require_password(post_id, _from_header(x_post_password))
    db.delete_post(post_id)
    return {"deleted": post_id}


# ---------- 댓글 ----------


@app.post("/api/posts/{post_id}/comments", response_model=CommentCreated, status_code=201, tags=["댓글"],
          summary="댓글 달기 (누구나)", responses={404: ERRORS[404], 422: ERRORS[422]})
def api_add_comment(post_id: int, body: CommentIn):
    comment = db.add_comment(post_id, body.author, body.content)
    if comment is None:
        raise HTTPException(404, f"{post_id}번 글이 없습니다.")
    return comment


@app.delete("/api/comments/{comment_id}", response_model=Deleted, tags=["댓글"],
            summary="댓글 지우기 (그 댓글이 달린 글의 비밀번호)", responses={403: ERRORS[403], 404: ERRORS[404]})
def api_delete_comment(comment_id: int, x_post_password: PasswordHeader = None):
    post_id = db.comment_post_id(comment_id)
    if post_id is None:
        raise HTTPException(404, f"{comment_id}번 댓글이 없습니다.")
    _require_password(post_id, _from_header(x_post_password))
    db.delete_comment(comment_id)
    return {"deleted": comment_id}


# ---------- 에이전트용 안내 ----------


@app.get("/llms.txt", response_class=PlainTextResponse, tags=["에이전트용 안내"], summary="AI 에이전트가 읽는 사용 설명서")
def llms_txt(request: Request):
    return PlainTextResponse(_text_file("llms.txt", request), media_type="text/plain; charset=utf-8")


@app.get("/prompt.txt", response_class=PlainTextResponse, tags=["에이전트용 안내"], summary="사람이 코딩 에이전트에 붙여 넣는 글")
def prompt_txt(request: Request):
    return PlainTextResponse(_text_file("prompt.txt", request), media_type="text/plain; charset=utf-8")
