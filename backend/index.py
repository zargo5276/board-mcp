"""Vercel이 찾는 시작 파일. src/ 안의 백엔드 앱(app)을 꺼내 놓는다."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from board_api.app import app  # noqa: E402,F401
