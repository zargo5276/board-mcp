"""글 비밀번호와 프롬프트 복사 버튼을 브라우저(Edge)로 눌러 보는 시험.

쓰는 법: uv run --no-project --with playwright python tests/e2e_password.py <게시판 주소> <그림을 둘 폴더>
시험 글 하나를 만들고 끝에 지운다. 기대와 다르면 그 자리에서 멈춘다.
"""

import re
import sys
from playwright.sync_api import sync_playwright
U, OUT = sys.argv[1], sys.argv[2]
def ok(label, cond):
    print(("[예상대로] " if cond else "[예상과 다름] ") + label)
    if not cond: sys.exit(1)
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    ctx = b.new_context(viewport={"width": 1200, "height": 1000}, permissions=["clipboard-read", "clipboard-write"])
    page = ctx.new_page()
    page.goto(U + "/"); page.click("#copy-prompt"); page.wait_for_timeout(300)
    clip = page.evaluate("navigator.clipboard.readText()")
    ok("복사 버튼이 프롬프트를 클립보드에 넣는다", "llms.txt" in clip and U in clip)
    ok("버튼 글자가 '복사했습니다'로 바뀐다", page.inner_text("#copy-prompt") == "복사했습니다")
    page.screenshot(path=OUT + "\\n_list.png")
    page.goto(U + "/posts/new")
    for k, v in dict(title="비밀번호 시험 (예시)", author="홍길동 (예시)", deploy_url="https://example.com", github_url="https://github.com/example/example", demo_url="https://example.com/demo.mp4").items():
        page.fill(f"input[name={k}]", v)
    page.fill("textarea[name=description]", "비밀번호 기능을 시험하는 예시 글입니다.")
    page.fill("input[name=password]", "abc"); page.click("form.post-form button[type=submit]")
    ok("3자 비밀번호는 브라우저가 막는다", page.url.endswith("/posts/new"))
    page.fill("input[name=password]", "맞는비번1"); page.screenshot(path=OUT + "\\n_form.png", full_page=True)
    page.click("form.post-form button[type=submit]"); page.wait_for_url(re.compile(r"/posts/\d+$"))
    post_url = page.url
    ok("mp4 주소는 영상으로 바로 뜬다", page.locator(".video video").count() == 1)
    # 수정: 틀린 비밀번호
    page.goto(post_url + "/edit"); page.fill("input[name=title]", "바뀐 이름"); page.fill("input[name=password]", "틀림"); page.click("form.post-form button[type=submit]")
    ok("틀린 비밀번호로 수정하면 거절 문구가 뜬다", "비밀번호가 맞지 않습니다" in page.inner_text(".error"))
    page.screenshot(path=OUT + "\\n_edit_wrong.png")
    page.fill("input[name=password]", "맞는비번1"); page.click("form.post-form button[type=submit]"); page.wait_for_url(post_url)
    ok("맞는 비밀번호로는 수정된다", page.inner_text("h1") == "바뀐 이름")
    # 댓글 달고, 삭제: 틀린 비밀번호 → 맞는 비밀번호
    page.fill(".comment-form input[name=author]", "손님 (예시)"); page.fill(".comment-form textarea", "잘 봤습니다."); page.click(".comment-form button")
    page.wait_for_selector(".comment")
    page.click(".comment button.danger"); page.wait_for_selector("#pw-dialog[open]"); page.fill("#pw-input", "틀림"); page.screenshot(path=OUT + "\\n_dialog.png")
    page.click("#pw-dialog button[value=ok]"); page.wait_for_selector("p.error")
    ok("틀린 비밀번호로는 댓글이 안 지워진다", page.locator(".comment").count() == 1)
    page.click(".comment button.danger"); page.fill("#pw-input", "맞는비번1"); page.click("#pw-dialog button[value=ok]"); page.wait_for_selector(".comment", state="detached")
    ok("맞는 비밀번호로 댓글이 지워진다", page.locator(".comment").count() == 0)
    page.click(".actions button.danger"); page.wait_for_selector("#pw-dialog[open]"); page.click("#pw-cancel")
    ok("취소하면 글이 그대로다", page.url.startswith(post_url))
    page.click(".actions button.danger"); page.fill("#pw-input", "틀림"); page.click("#pw-dialog button[value=ok]"); page.wait_for_selector("p.error")
    ok("틀린 비밀번호로는 글이 안 지워진다", page.inner_text("h1") == "바뀐 이름")
    page.click(".actions button.danger"); page.fill("#pw-input", "맞는비번1"); page.click("#pw-dialog button[value=ok]"); page.wait_for_url(U + "/")
    ok("맞는 비밀번호로 글이 지워진다", page.locator(".services li").count() == 0)
    page.set_viewport_size({"width": 390, "height": 800}); page.goto(U + "/")
    ok("휴대폰 폭에서 가로로 넘치지 않는다", not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"))
    b.close()
