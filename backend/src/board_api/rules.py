"""소개 글 하나에 꼭 들어가야 하는 항목과 그 검사. 브라우저 화면과 /api 주소가 같은 규칙을 쓴다."""

import hashlib
import hmac
import os
import re
from urllib.parse import parse_qs, urlparse

# (저장하는 이름, 화면에 보이는 이름, 최대 글자 수)
FIELDS = [
    ("title", "서비스 이름", 200),
    ("author", "저자", 50),
    ("description", "설명", 10000),
    ("github_url", "깃허브 링크", 500),
    ("demo_url", "데모 영상 링크", 500),
    ("deploy_url", "배포 링크", 500),
]

_URL = re.compile(r"^https?://[^\s/]+\.[^\s]+$", re.IGNORECASE)
_GITHUB = re.compile(r"^https://github\.com/[\w.-]+/[\w.-]+", re.IGNORECASE)


def clean_post(raw: dict) -> tuple[dict, list[str]]:
    """앞뒤 공백을 떼고 검사한다. (다듬은 값, 문제 목록)을 돌려준다. 문제 목록이 비어 있으면 통과다."""
    data: dict[str, str] = {}
    errors: list[str] = []
    for key, label, max_len in FIELDS:
        value = str(raw.get(key) or "").strip()
        data[key] = value
        if not value:
            errors.append(f"{label}: 꼭 적어야 합니다.")
        elif len(value) > max_len:
            errors.append(f"{label}: {max_len}자 이하로 적어 주세요.")
        elif key.endswith("_url") and not _URL.match(value):
            errors.append(f"{label}: http:// 또는 https://로 시작하는 주소를 적어 주세요.")
        elif key == "github_url" and not _GITHUB.match(value):
            errors.append(f"{label}: https://github.com/아이디/저장소 꼴로 적어 주세요.")
    return data, errors


def youtube_embed(url: str) -> str | None:
    """유튜브 주소면 글 화면에 바로 틀 수 있는 주소로 바꾼다. 유튜브가 아니면 None."""
    try:
        u = urlparse(url)
    except ValueError:
        return None
    host = (u.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    video_id = None
    if host == "youtu.be":
        video_id = u.path.strip("/").split("/")[0]
    elif host == "youtube.com":
        parts = u.path.strip("/").split("/")
        if parts[0] == "watch":
            video_id = (parse_qs(u.query).get("v") or [None])[0]
        elif parts[0] in ("shorts", "embed", "live") and len(parts) > 1:
            video_id = parts[1]
    if video_id and re.fullmatch(r"[\w-]{6,20}", video_id):
        return f"https://www.youtube-nocookie.com/embed/{video_id}"
    return None


# ---------- 글 비밀번호 ----------
# 글을 올릴 때 정하고, 그 글을 고치거나 지울 때 다시 적는다. 비밀번호 자체는 저장하지 않고
# 되돌릴 수 없게 바꾼 값(scrypt)만 저장한다. 그래서 잊으면 찾을 수 없다.

PASSWORD_MIN, PASSWORD_MAX = 4, 100


def password_error(password: str) -> str | None:
    if len(password) < PASSWORD_MIN:
        return f"비밀번호: {PASSWORD_MIN}자 이상으로 정해 주세요."
    if len(password) > PASSWORD_MAX:
        return f"비밀번호: {PASSWORD_MAX}자 이하로 정해 주세요."
    return None


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1)
    except ValueError:
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def video_file(url: str) -> str | None:
    """.mp4나 .webm으로 끝나는 https 주소면 글 화면에서 바로 틀 수 있다. 아니면 None."""
    try:
        u = urlparse(url)
    except ValueError:
        return None
    if u.scheme == "https" and u.path.lower().endswith((".mp4", ".webm")):
        return url
    return None


def demo_embed(url: str) -> dict | None:
    """데모 영상을 화면에 바로 틀 수 있으면 그 방법을 알려 준다. 웹과 앱이 같은 판단을 쓰게 하려는 것이다.

    {"kind": "youtube", "url": 끼워 넣는 주소} 또는 {"kind": "file", "url": 영상 파일 주소}. 바로 틀 수 없으면 None.
    """
    if embed := youtube_embed(url):
        return {"kind": "youtube", "url": embed}
    if file := video_file(url):
        return {"kind": "file", "url": file}
    return None


def describe() -> dict:
    """항목 규칙을 프로그램이 읽을 수 있는 꼴로 내놓는다. 화면이 입력 칸을 만들 때 쓴다."""
    kinds = {"description": "text", "github_url": "github", "demo_url": "url", "deploy_url": "url"}
    return {
        "fields": [{"name": k, "label": label, "max_length": n, "kind": kinds.get(k, "line"), "required": True}
                   for k, label, n in FIELDS],
        "password": {"min_length": PASSWORD_MIN, "max_length": PASSWORD_MAX},
        "comment": {"author_max_length": 50, "content_max_length": 2000},
    }
