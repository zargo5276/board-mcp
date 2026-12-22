"""게시판 웹사이트. `uv run web`으로 켠다."""

import os


def main() -> None:
    import uvicorn

    uvicorn.run(
        "web.app:app",
        host=os.environ.get("BOARD_HOST", "127.0.0.1"),
        port=int(os.environ.get("BOARD_PORT", "8000")),
    )
