"""배포된 웹 서비스의 데모 영상을 녹화한다. (board record 명령이 부른다. 플러그인의 scripts/record_demo.py와 같은 내용이다.)

쓰는 법:
    uv run --with playwright python record_demo.py <서비스 주소> --mode user --out demo.webm
    uv run --with playwright python record_demo.py <서비스 주소> --mode auto --seconds 20 --out demo.webm

--mode user: 브라우저 창이 뜬다. 사람이 직접 서비스를 써 보이고 창을 닫으면 그때까지가 영상으로 남는다.
--mode auto: 창 없이 연 뒤 화면을 천천히 내렸다 올리며 녹화한다. 누르고 입력하는 장면이 필요하면
             이 파일을 고치지 말고 --mode user를 쓰거나, 같은 방식(record_video_dir)으로 차례를 직접 짠다.

PC에 깔린 Edge나 Chrome을 쓴다. 녹화 도구(ffmpeg)가 없으면 처음 한 번 저절로 내려받는다. 둘 다 없으면 `uv run --with playwright playwright install chromium`을 먼저 한다.
화면에 실제 개인정보, 비밀번호, 열쇠가 나오지 않게 한다. 로그인이 필요하면 시험용 계정을 쓴다.
"""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import Error, sync_playwright

SIZE = {"width": 1280, "height": 720}


def launch(p, headless: bool):
    last = None
    for channel in ("msedge", "chrome", None):
        try:
            return p.chromium.launch(channel=channel, headless=headless) if channel else p.chromium.launch(headless=headless)
        except Error as e:
            last = e
    raise SystemExit(f"브라우저를 열지 못했습니다. Edge나 Chrome을 설치하거나 playwright install chromium을 실행하세요.\n{last}")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="배포된 웹 서비스의 데모 영상을 녹화한다.")
    ap.add_argument("url")
    ap.add_argument("--out", default="demo.webm")
    ap.add_argument("--mode", choices=("user", "auto"), default="user")
    ap.add_argument("--seconds", type=int, default=None, help="user는 최대 길이(기본 180), auto는 녹화 길이(기본 20)")
    args = ap.parse_args()
    seconds = args.seconds or (180 if args.mode == "user" else 20)
    out = Path(args.out).resolve()
    tmp = Path(tempfile.mkdtemp(prefix="record_demo_"))

    with sync_playwright() as p:
        browser = launch(p, headless=args.mode == "auto")
        context = browser.new_context(viewport=SIZE, record_video_dir=str(tmp), record_video_size=SIZE)
        try:
            page = context.new_page()
        except Error as e:
            if "ffmpeg" not in str(e).lower():
                raise
            # 녹화에는 Playwright가 쓰는 ffmpeg(영상 저장 도구)가 필요하다. 없으면 한 번 내려받고 다시 연다.
            print("녹화 도구(ffmpeg)를 내려받습니다. 처음 한 번만 합니다.", flush=True)
            subprocess.run([sys.executable, "-m", "playwright", "install", "ffmpeg"], check=True)
            context.close()
            context = browser.new_context(viewport=SIZE, record_video_dir=str(tmp), record_video_size=SIZE)
            page = context.new_page()
        page.goto(args.url, wait_until="load", timeout=60000)
        if args.mode == "user":
            print(f"브라우저 창에서 서비스를 써 보이세요. 창을 닫으면 녹화가 끝납니다. (최대 {seconds}초)", flush=True)
            try:
                page.wait_for_event("close", timeout=seconds * 1000)
            except Error:
                print("최대 길이에 닿아 녹화를 끝냅니다.", flush=True)
        else:
            page.wait_for_timeout(2000)
            steps = max(1, (seconds - 4) * 5)
            for i in range(steps):  # 앞의 절반은 내리고 뒤의 절반은 올린다
                page.mouse.wheel(0, 60 if i < steps // 2 else -60)
                page.wait_for_timeout(200)
            page.wait_for_timeout(2000)
        video = page.video
        context.close()  # 닫아야 영상 파일이 완성된다
        saved = Path(video.path())
        browser.close()

    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(saved), out)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"저장: {out} ({out.stat().st_size / 1_000_000:.1f}MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
