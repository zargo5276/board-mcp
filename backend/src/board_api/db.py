"""웹 서비스 소개 글과 댓글을 저장하고 꺼내는 함수 모음.

저장하는 곳은 두 가지다. 환경 변수 DATABASE_URL(또는 POSTGRES_URL)이 있으면 그 Postgres
데이터베이스에, 없으면 SQLite 파일 하나에 저장한다. PC에서 켤 때는 SQLite, 배포한 곳에서는
Postgres를 쓴다. 배포한 서버는 파일을 남겨 둘 수 없기 때문이다.
"""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATABASE_URL = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
IS_PG = bool(DATABASE_URL)
# SQLite의 기본 저장 파일은 web/board.db. 환경 변수 BOARD_DB로 다른 파일을 가리킬 수 있다.
DB_PATH = Path(os.environ.get("BOARD_DB") or Path(__file__).resolve().parents[2] / "board.db")
KST = timezone(timedelta(hours=9))  # 서버가 어느 나라에 있든 시각은 한국 시간으로 적는다

_PK = "SERIAL PRIMARY KEY" if IS_PG else "INTEGER PRIMARY KEY AUTOINCREMENT"
SCHEMA = [
    f"""CREATE TABLE IF NOT EXISTS posts (
        id          {_PK},
        title       TEXT NOT NULL,              -- 서비스 이름
        author      TEXT NOT NULL,              -- 저자
        description TEXT NOT NULL,              -- 설명
        github_url  TEXT NOT NULL DEFAULT '',   -- 깃허브 링크
        demo_url    TEXT NOT NULL DEFAULT '',   -- 데모 영상 링크
        deploy_url  TEXT NOT NULL DEFAULT '',   -- 배포 링크
        password_hash TEXT,                     -- 글 비밀번호를 되돌릴 수 없게 바꾼 값
        created_at  TEXT NOT NULL,
        updated_at  TEXT NOT NULL
    )""",
    f"""CREATE TABLE IF NOT EXISTS comments (
        id         {_PK},
        post_id    INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
        author     TEXT NOT NULL,
        content    TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_comments_post ON comments(post_id)",
]

POST_FIELDS = ("title", "author", "description", "github_url", "demo_url", "deploy_url")


def _now() -> str:
    return datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S")


class _Conn:
    """같은 SQL 문장(자리 표시는 ?)을 SQLite와 Postgres 양쪽에서 돌리기 위한 얇은 껍데기."""

    def __init__(self, raw):
        self.raw = raw

    def execute(self, sql: str, params=()):
        if IS_PG:
            sql = sql.replace("?", "%s")
        cur = self.raw.cursor()
        cur.execute(sql, tuple(params))
        return cur


@contextmanager
def connect():
    if IS_PG:
        import psycopg
        from psycopg.rows import dict_row

        # prepare_threshold=None: 연결을 여럿이 나눠 쓰는 주소(pooler)에서도 문제가 없게 한다
        raw = psycopg.connect(DATABASE_URL, row_factory=dict_row, prepare_threshold=None)
    else:
        raw = sqlite3.connect(DB_PATH)
        raw.row_factory = sqlite3.Row
        raw.execute("PRAGMA foreign_keys = ON")  # 글을 지우면 그 글의 댓글도 함께 지운다
    try:
        yield _Conn(raw)
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()


def init() -> None:
    with connect() as conn:
        for statement in SCHEMA:
            conn.execute(statement)
        if IS_PG:
            conn.execute("ALTER TABLE posts ADD COLUMN IF NOT EXISTS password_hash TEXT")
            return
        # 링크 칸이 없던 예전 저장 파일을 지금 꼴로 맞춘다. 예전 글의 링크는 빈 값으로 남는다.
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(posts)")}
        if "content" in columns and "description" not in columns:
            conn.execute("ALTER TABLE posts RENAME COLUMN content TO description")
        for name in ("github_url", "demo_url", "deploy_url"):
            if name not in columns:
                conn.execute(f"ALTER TABLE posts ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")
        if "password_hash" not in columns:
            conn.execute("ALTER TABLE posts ADD COLUMN password_hash TEXT")


def _search(q: str) -> tuple[str, list]:
    """검색어가 있으면 이름, 저자, 설명에서 찾는 조건을 만든다. 대소문자는 가리지 않는다."""
    q = q.strip()
    if not q:
        return "", []
    like = "%" + q.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    cond = " OR ".join(f"LOWER(p.{c}) LIKE ? ESCAPE '\\'" for c in ("title", "author", "description"))
    return f"WHERE {cond}", [like, like, like]


def count_posts(q: str = "") -> int:
    where, params = _search(q)
    with connect() as conn:
        return conn.execute(f"SELECT COUNT(*) AS n FROM posts p {where}", params).fetchone()["n"]


def list_posts(limit: int = 20, offset: int = 0, q: str = "") -> list[dict]:
    where, params = _search(q)
    with connect() as conn:
        rows = conn.execute(
            f"""
            SELECT p.id, p.title, p.author, substr(p.description, 1, 120) AS summary,
                   p.github_url, p.demo_url, p.deploy_url, p.created_at, p.updated_at,
                   (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count
            FROM posts p {where} ORDER BY p.id DESC LIMIT ? OFFSET ?
            """,
            (*params, limit, offset),
        ).fetchall()
        return [dict(r) for r in rows]


def get_post(post_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if row is None:
            return None
        post = dict(row)
        # 바꿔 저장한 비밀번호는 밖으로 내보내지 않는다. 있는지 없는지만 알린다.
        post["has_password"] = bool(post.pop("password_hash", None))
        comments = conn.execute(
            "SELECT id, author, content, created_at FROM comments WHERE post_id = ? ORDER BY id",
            (post_id,),
        ).fetchall()
        post["comments"] = [dict(c) for c in comments]
        return post


def get_password_hash(post_id: int) -> str | None:
    """글에 걸린 비밀번호(바꿔 저장한 값). 비밀번호 없이 올라간 예전 글이면 None."""
    with connect() as conn:
        row = conn.execute("SELECT password_hash FROM posts WHERE id = ?", (post_id,)).fetchone()
        return row["password_hash"] if row else None


def comment_post_id(comment_id: int) -> int | None:
    with connect() as conn:
        row = conn.execute("SELECT post_id FROM comments WHERE id = ?", (comment_id,)).fetchone()
        return row["post_id"] if row else None


def create_post(data: dict, password_hash: str | None = None) -> dict:
    now = _now()
    with connect() as conn:
        cur = conn.execute(
            f"INSERT INTO posts ({', '.join(POST_FIELDS)}, password_hash, created_at, updated_at) "
            f"VALUES ({', '.join('?' * len(POST_FIELDS))}, ?, ?, ?) RETURNING id",
            (*(data[f] for f in POST_FIELDS), password_hash, now, now),
        )
        post_id = cur.fetchone()["id"]
    return get_post(post_id)


def update_post(post_id: int, data: dict) -> dict | None:
    with connect() as conn:
        cur = conn.execute(
            f"UPDATE posts SET {', '.join(f'{f} = ?' for f in POST_FIELDS)}, updated_at = ? WHERE id = ?",
            (*(data[f] for f in POST_FIELDS), _now(), post_id),
        )
        if cur.rowcount == 0:
            return None
    return get_post(post_id)


def delete_post(post_id: int) -> bool:
    with connect() as conn:
        return conn.execute("DELETE FROM posts WHERE id = ?", (post_id,)).rowcount > 0


def add_comment(post_id: int, author: str, content: str) -> dict | None:
    with connect() as conn:
        if conn.execute("SELECT 1 FROM posts WHERE id = ?", (post_id,)).fetchone() is None:
            return None
        now = _now()
        cur = conn.execute(
            "INSERT INTO comments (post_id, author, content, created_at) VALUES (?, ?, ?, ?) RETURNING id",
            (post_id, author, content, now),
        )
        return {"id": cur.fetchone()["id"], "post_id": post_id, "author": author, "content": content, "created_at": now}


def delete_comment(comment_id: int) -> int | None:
    """댓글을 지우고 그 댓글이 달려 있던 글의 번호를 돌려준다. 없는 댓글이면 None."""
    with connect() as conn:
        row = conn.execute("SELECT post_id FROM comments WHERE id = ?", (comment_id,)).fetchone()
        if row is None:
            return None
        conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
        return row["post_id"]
