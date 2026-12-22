"""브라우저(Edge)를 실제로 띄워 게시판을 눌러 보고, 걸음마다 화면을 그림으로 남기는 시험.

쓰는 법 (게시판을 빈 저장 파일로 켠 뒤):
    uv run --with playwright python tests/e2e_browser.py <주소> <그림 폴더> <단계>

단계
    people  사람이 브라우저로 하는 일: 빈 목록, 글쓰기, 거절, 올리기, 수정, 댓글 달기와 지우기
    after   Claude Code가 글과 댓글을 올린 뒤의 화면, 글 지우기, 휴대폰 폭
걸음마다 기대한 것과 다르면 그 자리에서 멈춘다(AssertionError).
"""

import sys
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

BASE, OUT, PHASE = sys.argv[1].rstrip("/"), Path(sys.argv[2]), sys.argv[3]
OUT.mkdir(parents=True, exist_ok=True)

SAMPLE = {
    "title": "할일수첩 (예시)",
    "author": "홍길동 (예시)",
    "deploy_url": "https://example.com",
    "github_url": "https://github.com/example/todo-note",
    "demo_url": "https://www.youtube.com/watch?v=jNQXAC9IVRw",
    "description": "오늘 할 일을 적고 끝낸 일을 지우는 웹 서비스입니다.\n\n시험을 위해 올린 예시 글이며 배포 링크와 깃허브 링크는 실제 서비스가 아닙니다.",
}


def shot(page: Page, name: str, note: str) -> None:
    page.screenshot(path=OUT / f"{name}.png", full_page=True)
    print(f"[그림] {name}.png  {note}")


def fill(page: Page, values: dict) -> None:
    for key, value in values.items():
        page.fill(f"[name={key}]", value)


def people(page: Page) -> None:
    page.goto(BASE + "/")
    expect(page.locator(".empty")).to_contain_text("아직 소개된 서비스가 없습니다")
    shot(page, "t01_빈_목록", "글이 하나도 없는 처음 화면")

    page.click("text=서비스 소개하기")
    expect(page).to_have_url(BASE + "/posts/new")
    shot(page, "t02_글쓰기_빈칸", "서비스 소개하기 화면")

    # 링크 세 개를 비운 채 올리기를 누른다. 브라우저가 먼저 막아야 한다.
    fill(page, {k: SAMPLE[k] for k in ("title", "author", "description")})
    page.click("button:has-text('올리기')")
    expect(page).to_have_url(BASE + "/posts/new")
    message = page.eval_on_selector("[name=deploy_url]", "e => e.validationMessage")
    assert message, "브라우저가 빈 배포 링크를 막지 않았다"
    print(f"[확인] 브라우저가 올리기를 막고 배포 링크 칸에 띄운 말: {message}")
    page.focus("[name=deploy_url]")
    shot(page, "t03_브라우저가_막음", "링크를 비우고 올리기를 누른 뒤. 주소가 그대로 /posts/new다")

    # 브라우저의 검사를 끄고 보내서 웹사이트의 검사만 남긴다. 깃허브 칸에는 깃허브가 아닌 주소를 넣는다.
    page.fill("[name=github_url]", "https://gitlab.com/example/todo-note")
    page.eval_on_selector("form.post-form", "f => f.noValidate = true")
    page.click("button:has-text('올리기')")
    errors = page.locator("ul.error li")
    expect(errors).to_have_count(3)
    expect(errors.nth(0)).to_contain_text("깃허브 링크: https://github.com/아이디/저장소 꼴로")
    expect(page.locator("[name=title]")).to_have_value(SAMPLE["title"])
    shot(page, "t04_웹사이트가_거절", "브라우저 검사를 끄고 보냈을 때 웹사이트가 돌려준 화면")

    fill(page, SAMPLE)
    shot(page, "t05_여섯_항목_채움", "여섯 항목을 모두 채운 화면")
    page.click("button:has-text('올리기')")
    expect(page).to_have_url(BASE + "/posts/1")
    expect(page.locator("h1")).to_have_text(SAMPLE["title"])
    expect(page.locator(".links a")).to_have_count(3)
    expect(page.locator(".video iframe")).to_have_attribute("src", "https://www.youtube-nocookie.com/embed/jNQXAC9IVRw")
    page.wait_for_timeout(2500)  # 유튜브 칸이 그려질 시간
    shot(page, "t06_올린_글", "올린 직후의 글 화면. 링크 세 개와 유튜브 영상 칸")

    page.goto(BASE + "/")
    expect(page.locator(".services li")).to_have_count(1)
    shot(page, "t07_목록에_한_개", "목록에 방금 올린 서비스가 보인다")

    page.click("text=할일수첩 (예시)")
    page.click("a:has-text('수정')")
    expect(page).to_have_url(BASE + "/posts/1/edit")
    expect(page.locator("[name=deploy_url]")).to_have_value(SAMPLE["deploy_url"])
    page.fill("[name=deploy_url]", "https://example.org/todo")
    shot(page, "t08_수정_화면", "수정 화면. 지금 값이 채워져 있고 배포 링크만 바꿨다")
    page.wait_for_timeout(1100)  # 수정 시각이 등록 시각과 달라지게
    page.click("button:has-text('저장')")
    expect(page).to_have_url(BASE + "/posts/1")
    expect(page.locator(".links a").first).to_have_text("https://example.org/todo")
    expect(page.locator(".post .meta")).to_contain_text("수정")
    page.wait_for_timeout(1500)
    shot(page, "t09_수정한_글", "배포 링크가 바뀌고 수정 시각이 붙었다")

    page.fill(".comment-form [name=author]", "손님 (예시)")
    page.fill(".comment-form [name=content]", "화면이 깔끔하네요. 잘 봤습니다.")
    page.click("button:has-text('댓글 달기')")
    expect(page.locator(".comment")).to_have_count(1)
    expect(page.locator(".comments h2")).to_contain_text("1")
    page.locator("#comments").scroll_into_view_if_needed()
    page.wait_for_timeout(800)
    shot(page, "t10_댓글_달림", "댓글이 달렸다")

    page.once("dialog", lambda d: (print(f"[확인] 지우기 전에 뜬 물음: {d.message}"), d.accept()))
    page.click(".comment button:has-text('삭제')")
    expect(page.locator(".comment")).to_have_count(0)
    print("[확인] 댓글을 지운 뒤 댓글 수: 0")

    response = page.goto(BASE + "/posts/999")
    assert response.status == 404, f"없는 글이 {response.status}로 왔다"
    print("[확인] 없는 글 주소(/posts/999)의 응답 코드: 404")


def after(page: Page) -> None:
    page.goto(BASE + "/")
    expect(page.locator(".services li")).to_have_count(2)
    expect(page.locator(".services li").first).to_contain_text("날씨알림")
    shot(page, "t11_Claude가_올린_뒤_목록", "Claude Code가 올린 글이 목록 맨 위에 보인다")

    page.click("text=날씨알림")
    expect(page).to_have_url(BASE + "/posts/2")
    expect(page.locator(".comment")).to_have_count(1)
    expect(page.locator(".comment .meta")).to_contain_text("Claude")
    shot(page, "t12_Claude가_올린_글과_댓글", "Claude Code가 올린 글과, Claude Code가 단 댓글")

    page.set_viewport_size({"width": 390, "height": 800})
    page.goto(BASE + "/")
    shot(page, "t13_휴대폰_폭_목록", "폭 390의 목록")
    page.goto(BASE + "/posts/2")
    shot(page, "t14_휴대폰_폭_글", "폭 390의 글 화면")
    page.set_viewport_size({"width": 1100, "height": 800})

    page.goto(BASE + "/posts/1")
    page.once("dialog", lambda d: (print(f"[확인] 지우기 전에 뜬 물음: {d.message}"), d.accept()))
    page.click(".actions button:has-text('삭제')")
    expect(page).to_have_url(BASE + "/")
    expect(page.locator(".services li")).to_have_count(1)
    shot(page, "t15_글을_지운_뒤_목록", "1번 글을 지운 뒤. Claude Code가 올린 글만 남았다")


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")
    page = browser.new_page(viewport={"width": 1100, "height": 800}, locale="ko-KR")
    {"people": people, "after": after}[PHASE](page)
    print(f"[결과] {PHASE} 단계 통과")
    browser.close()
