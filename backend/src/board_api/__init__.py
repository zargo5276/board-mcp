"""웹 서비스 소개 게시판의 백엔드. 화면은 그리지 않고 /api 주소로 자료(JSON)만 주고받는다. `uv run board-api`로 켠다."""

import os


def main() -> None:
    import uvicorn

    uvicorn.run(
        "board_api.app:app",
        host=os.environ.get("BOARD_HOST", "127.0.0.1"),
        port=int(os.environ.get("BOARD_PORT", "8000")),
    )
