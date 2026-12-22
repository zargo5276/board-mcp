"""웹 프론트(리액트)를 브라우저(Edge)로 실제로 눌러 보는 시험.

쓰는 법: uv run --no-project --with playwright python tests/e2e_web.py <게시판 주소> <그림을 둘 폴더>
시험 글 하나를 만들고 끝에 지운다. 기대와 다르면 그 자리에서 멈춘다.
"""

import re
import sys
import time

from playwright.sync_api import sync_playwright

U, OUT = sys.argv[1].rstrip("/"), sys.argv[2]
TITLE = f"화면 시험 {int(time.time())} (예시)"
RIGHT, WRONG = "맞는비번1", "틀림"
SUBMIT = "form.post-form button[type=submit]"
DELETE_POST = "article .actions button.danger"
DIALOG_OK = "#pw-dialog button[type=submit]"


def ok(label, cond):
    print(("[예상대로] " if cond else "[예상과 다름] ") + label)
    if not cond:
        sys.exit(1)


def shot(page, name, **kw):
    page.screenshot(path=f"{OUT}\\{name}.png", **kw)


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")
    ctx = browser.new_context(viewport={"width": 1200, "height": 1000}, permissions=["clipboard-read", "clipboard-write"])
    page = ctx.new_page()
    failed = []
    page.on("pageerror", lambda e: failed.append(str(e)))

    # 목록과 프롬프트 복사
    page.goto(U + "/")
    page.wait_for_function("document.querySelector('#agent-prompt').textContent.length > 50")
    page.click("#copy-prompt")
    page.wait_for_timeout(300)
    clip = page.evaluate("navigator.clipboard.readText()")
    ok("복사 버튼이 프롬프트를 클립보드에 넣는다", "llms.txt" in clip and U in clip)
    ok("버튼 글자가 '복사했습니다'로 바뀐다", page.inner_text("#copy-prompt") == "복사했습니다")

    # 글쓰기
    page.click("text=서비스 소개하기")
    page.wait_for_url(U + "/posts/new")
    values = dict(title=TITLE, author="홍길동 (예시)", deploy_url="https://example.com",
                  github_url="https://github.com/example/example", demo_url="https://example.com/demo.mp4")
    for k, v in values.items():
        page.fill(f"input[name={k}]", v)
    page.fill("textarea[name=description]", "화면을 시험하는 예시 글입니다.\n둘째 줄입니다.")
    page.fill("input[name=password]", "abc")
    page.click(SUBMIT)
    ok("3자 비밀번호는 브라우저가 막는다", page.url.endswith("/posts/new"))
    page.fill("input[name=github_url]", "https://github.com/example")
    page.fill("input[name=password]", RIGHT)
    page.eval_on_selector("form.post-form", "f => f.noValidate = true")
    page.click(SUBMIT)
    page.wait_for_selector("ul.error")
    ok("브라우저 검사를 꺼도 백엔드가 깃허브 주소를 거절한다", "깃허브 링크" in page.inner_text("ul.error"))
    page.fill("input[name=github_url]", values["github_url"])
    shot(page, "w_form", full_page=True)
    page.click(SUBMIT)
    page.wait_for_url(re.compile(r"/posts/\d+$"))
    post_url = page.url
    page.wait_for_selector("article.post")
    ok("올린 글이 화면에 뜬다", page.inner_text("h1") == TITLE)
    ok("mp4 주소는 영상으로 바로 뜬다", page.locator(".video video").count() == 1)

    # 주소를 직접 열어도(새로 고침) 같은 글이 뜬다
    page.reload()
    page.wait_for_selector("article.post")
    ok("글 주소를 새로 고쳐도 그 글이 뜬다", page.inner_text("h1") == TITLE)
    ok("탭 제목에 글 이름이 들어간다", TITLE in page.title())

    # 수정: 틀린 비밀번호, 맞는 비밀번호
    page.click("text=수정")
    page.wait_for_selector("form.post-form")
    page.fill("input[name=title]", TITLE + " 고침")
    page.fill("input[name=password]", WRONG)
    page.click(SUBMIT)
    page.wait_for_selector("ul.error")
    ok("틀린 비밀번호로 수정하면 거절 문구가 뜬다", "비밀번호가 맞지 않습니다" in page.inner_text("ul.error"))
    page.fill("input[name=password]", RIGHT)
    page.click(SUBMIT)
    page.wait_for_url(post_url)
    page.wait_for_selector("article.post")
    ok("맞는 비밀번호로는 수정된다", page.inner_text("h1") == TITLE + " 고침")

    # 검색
    page.goto(U + "/")
    page.fill("input[name=q]", "고침")
    page.click(".search button")
    page.wait_for_selector(".searched")
    page.wait_for_selector(".services li")
    ok("검색하면 그 글이 나온다", TITLE + " 고침" in page.inner_text(".services"))
    shot(page, "w_search")
    page.fill("input[name=q]", "없는낱말zzz")
    page.click(".search button")
    page.wait_for_selector(".empty")
    ok("없는 낱말은 '찾는 서비스가 없습니다'로 답한다", "찾는 서비스가 없습니다" in page.inner_text(".empty"))

    # 댓글 달고 지우기
    page.goto(post_url)
    page.fill(".comment-form input[name=author]", "손님 (예시)")
    page.fill(".comment-form textarea", "잘 봤습니다.")
    page.click(".comment-form button")
    page.wait_for_selector(".comment")
    ok("댓글이 달린다", page.locator(".comment").count() == 1)
    page.click(".comment button.danger")
    page.wait_for_selector("#pw-dialog[open]")
    page.fill("#pw-input", WRONG)
    page.click(DIALOG_OK)
    page.wait_for_selector("#pw-dialog .error")
    shot(page, "w_dialog_wrong")
    ok("틀린 비밀번호로는 댓글이 안 지워지고 창에 이유가 뜬다", page.locator(".comment").count() == 1)
    page.fill("#pw-input", RIGHT)
    page.click(DIALOG_OK)
    page.wait_for_selector(".comment", state="detached")
    ok("맞는 비밀번호로 댓글이 지워진다", page.locator(".comment").count() == 0)

    # 글 지우기
    page.click(DELETE_POST)
    page.wait_for_selector("#pw-dialog[open]")
    page.click("#pw-cancel")
    ok("취소하면 글이 그대로다", page.url == post_url and page.locator("#pw-dialog").count() == 0)
    page.click(DELETE_POST)
    page.fill("#pw-input", WRONG)
    page.click(DIALOG_OK)
    page.wait_for_selector("#pw-dialog .error")
    ok("틀린 비밀번호로는 글이 안 지워진다", page.inner_text("h1") == TITLE + " 고침")
    page.fill("#pw-input", RIGHT)
    page.click(DIALOG_OK)
    page.wait_for_url(U + "/")
    page.wait_for_selector("h1 .count")
    ok("맞는 비밀번호로 글이 지워진다", TITLE not in page.inner_text("main"))
    page.goto(post_url)
    page.wait_for_selector(".empty")
    ok("지운 글의 주소는 '글이 없습니다'로 답한다", "글이 없습니다" in page.inner_text(".empty"))

    # 휴대폰 폭
    page.set_viewport_size({"width": 390, "height": 800})
    for path in ("/", "/posts/new"):
        page.goto(U + path)
        page.wait_for_selector(".agent pre")
        ok(f"휴대폰 폭에서 {path} 가 가로로 넘치지 않는다", not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"))
    ok("화면에서 프로그램 오류가 나지 않았다", not failed)
    browser.close()
