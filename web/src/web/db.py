"""게시판의 글과 댓글을 SQLite 파일 하나에 저장하고 꺼내는 함수 모음."""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

# 기본 저장 파일은 web/board.db. 환경 변수 BOARD_DB로 다른 파일을 가리킬 수 있다.
DB_PATH = Path(os.environ.get("BOARD_DB") or Path(__file__).resolve().parents[2] / "board.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL,
    author     TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS comments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id    INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    author     TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_comments_post ON comments(post_id);
"""


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")  # 글을 지우면 그 글의 댓글도 함께 지운다
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def count_posts() -> int:
    with connect() as conn:
        return conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0]


def list_posts(limit: int = 20, offset: int = 0) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT p.id, p.title, p.author, p.created_at, p.updated_at,
                   (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count
            FROM posts p ORDER BY p.id DESC LIMIT ? OFFSET ?
            """,
            (limit, offset),
        ).fetchall()
        return [dict(r) for r in rows]


def get_post(post_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if row is None:
            return None
        post = dict(row)
        comments = conn.execute(
            "SELECT id, author, content, created_at FROM comments WHERE post_id = ? ORDER BY id",
            (post_id,),
        ).fetchall()
        post["comments"] = [dict(c) for c in comments]
        return post


def create_post(title: str, author: str, content: str) -> dict:
    now = _now()
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO posts (title, author, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (title, author, content, now, now),
        )
        post_id = cur.lastrowid
    return get_post(post_id)


def update_post(post_id: int, title: str, content: str) -> dict | None:
    with connect() as conn:
        cur = conn.execute(
            "UPDATE posts SET title = ?, content = ?, updated_at = ? WHERE id = ?",
            (title, content, _now(), post_id),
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
            "INSERT INTO comments (post_id, author, content, created_at) VALUES (?, ?, ?, ?)",
            (post_id, author, content, now),
        )
        return {"id": cur.lastrowid, "post_id": post_id, "author": author, "content": content, "created_at": now}


def delete_comment(comment_id: int) -> int | None:
    """댓글을 지우고 그 댓글이 달려 있던 글의 번호를 돌려준다. 없는 댓글이면 None."""
    with connect() as conn:
        row = conn.execute("SELECT post_id FROM comments WHERE id = ?", (comment_id,)).fetchone()
        if row is None:
            return None
        conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
        return row["post_id"]
