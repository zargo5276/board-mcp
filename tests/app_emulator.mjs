// 휴대폰 앱을 Orca 에뮬레이터의 가상 안드로이드 휴대폰에서 실제로 눌러 보는 시험.
//
// 준비: 가상 휴대폰을 켜고(orca emulator attach <이름>) 앱을 띄워 목록 화면에 둔다. mobile/README.md 참고.
// 쓰는 법: node tests/app_emulator.mjs <그림을 둘 폴더>
// 시험 글 하나를 만들고 끝에 지운다. 기대와 다르면 그 자리에서 멈춘다.
// 누르기, 글자 넣기, 쓸기, 화면 읽기는 모두 `orca emulator` 명령으로 한다. 화면 그림만 adb로 받는다.

import { execFileSync, spawnSync } from 'node:child_process'
import { mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

const OUT = process.argv[2]
if (!OUT) throw new Error('그림을 둘 폴더를 적어 주세요.')
mkdirSync(OUT, { recursive: true })

const ORCA = process.env.ORCA_CLI_COMMAND || 'orca'
const SDK = process.env.ANDROID_HOME || join(process.env.LOCALAPPDATA ?? '', 'Android', 'Sdk')
const ADB = join(SDK, 'platform-tools', process.platform === 'win32' ? 'adb.exe' : 'adb')
const TITLE = `앱 시험 ${Math.floor(Date.now() / 1000)} (예시)`
const RIGHT = 'right-pw-1'
const WRONG = 'wrong'

const sleep = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms)

function orca(...args) {
  const run = spawnSync(ORCA, ['emulator', ...args, '--json'], { encoding: 'utf8', windowsHide: true })
  const reply = JSON.parse(run.stdout || '{}')
  if (!reply.ok) throw new Error(`orca emulator ${args[0]} 실패: ${reply.error?.message ?? run.stderr}`)
  return reply.result
}

/** 화면에 보이는 것들을 한 줄로 편 목록. */
function screen() {
  const nodes = []
  const walk = (node) => {
    if (node.bounds) nodes.push(node)
    for (const child of node.children ?? []) walk(child)
  }
  walk(orca('ax'))
  return nodes
}

const size = (() => {
  const root = screen()[0].bounds
  return { w: root.right, h: root.bottom }
})()

const texts = () => screen().map((n) => n.text).filter(Boolean)
const has = (text) => texts().some((t) => t.includes(text))
const byId = (id) => screen().find((n) => n.resourceId === id)

function waitFor(label, test, seconds = 20) {
  for (let i = 0; i < seconds * 2; i++) {
    const found = test()
    if (found) return found
    sleep(500)
  }
  ok(label, false)
}

function ok(label, cond) {
  console.log((cond ? '[예상대로] ' : '[예상과 다름] ') + label)
  if (!cond) {
    shot('실패한_화면')
    console.log('그때 화면의 글자: ' + texts().join(' | ').slice(0, 600))
    process.exit(1)
  }
}

function shot(name) {
  writeFileSync(join(OUT, `${name}.png`), execFileSync(ADB, ['exec-out', 'screencap', '-p'], { maxBuffer: 64 * 1024 * 1024 }))
}

function swipe(fromY, toY) {
  const points = [
    { type: 'begin', x: 0.5, y: fromY },
    { type: 'move', x: 0.5, y: (fromY + toY) / 2 },
    { type: 'end', x: 0.5, y: toY },
  ]
  orca('gesture', JSON.stringify(points))
  sleep(700)
}

const keyboardShown = () => String(orca('exec', '--command', 'dumpsys input_method')).includes('mInputShown=true')

function hideKeyboard() {
  if (keyboardShown()) {
    orca('button', 'back')
    sleep(600)
  }
}

/** 그 요소가 화면의 누를 수 있는 곳(제목 줄 아래, 아래쪽 막대 위)에 올 때까지 쓸어 넘기고 누른다. */
function tap(id) {
  hideKeyboard()
  for (let i = 0; i < 12; i++) {
    const node = byId(id)
    const middle = node && (node.bounds.top + node.bounds.bottom) / 2 / size.h
    if (node && middle > 0.12 && middle < 0.95) {
      orca('tap', String((node.bounds.left + node.bounds.right) / 2 / size.w), String(middle))
      sleep(700)
      return
    }
    if (node && middle <= 0.12) swipe(0.35, 0.65)
    else swipe(0.65, 0.35)
  }
  ok(`화면에서 ${id} 를 찾는다`, false)
}

function fill(id, text) {
  tap(id)
  // 이미 든 글자를 모두 고르고 지운다(Ctrl+A, 지우기).
  orca('exec', '--command', 'input keycombination 113 29')
  orca('exec', '--command', 'input keyevent 67')
  if (text) orca('type', text)
  sleep(500)
}

function top() {
  hideKeyboard()
  for (let i = 0; i < 4; i++) swipe(0.3, 0.8)
}

// ---------- 목록과 프롬프트 복사 ----------
ok('목록 화면이 떠 있다', Boolean(waitFor('목록 화면이 뜬다', () => byId('new-post'))))
shot('a01_목록')
// 버튼 글자는 2초 뒤에 되돌아가고 화면을 읽는 데 4초쯤 걸려서, 글자 대신 클립보드에 든 것을 검색 칸에 붙여 넣어 확인한다.
tap('copy-prompt')
tap('search-input')
orca('exec', '--command', 'input keycombination 113 50')
sleep(800)
ok('복사 버튼이 프롬프트를 클립보드에 넣는다', byId('search-input').text.includes('소개 글로 올려 줘'))
fill('search-input', '')
hideKeyboard()

// ---------- 글쓰기 ----------
tap('new-post')
waitFor('글쓰기 화면이 뜬다', () => byId('f-title'))
fill('f-title', TITLE)
fill('f-author', '홍길동 (예시)')
fill('f-deploy', 'https://example.com')
fill('f-github', 'https://github.com/example')
fill('f-demo', 'https://example.com/demo.mp4')
fill('f-description', '앱에서 올린 예시 글입니다.')
fill('f-password', 'abc')
tap('f-submit')
waitFor('백엔드의 거절 문구가 뜬다', () => has('깃허브 링크:'))
ok('깃허브 주소가 틀리고 비밀번호가 짧으면 백엔드가 이유를 알려 준다', has('깃허브 링크:') && has('비밀번호'))
shot('a02_글쓰기_거절')
fill('f-github', 'https://github.com/example/example')
fill('f-password', RIGHT)
top()
shot('a03_글쓰기')
tap('f-submit')
waitFor('올린 글 화면이 뜬다', () => byId('post-title'))
ok('올린 글이 화면에 뜬다', byId('post-title').text === TITLE)
ok('mp4 주소는 영상 칸으로 뜬다', Boolean(byId('demo-video')))
shot('a04_올린_글')

// ---------- 수정 ----------
tap('edit-post')
waitFor('수정 화면이 뜬다', () => byId('f-title'))
ok('수정 화면에 지금 값이 들어 있다', byId('f-title').text === TITLE)
fill('f-title', TITLE + ' 고침')
fill('f-password', WRONG)
tap('f-submit')
waitFor('틀린 비밀번호의 거절 문구가 뜬다', () => has('비밀번호가 맞지 않습니다'))
ok('틀린 비밀번호로 수정하면 거절 문구가 뜬다', true)
fill('f-password', RIGHT)
tap('f-submit')
waitFor('글 화면으로 돌아온다', () => byId('post-title')?.text === TITLE + ' 고침')
ok('맞는 비밀번호로는 수정된다', true)

// ---------- 댓글 ----------
fill('c-author', '손님 (예시)')
fill('c-content', '잘 봤습니다.')
tap('c-submit')
const comment = waitFor('댓글이 달린다', () => screen().find((n) => n.resourceId?.startsWith('delete-comment-')))
ok('댓글이 달린다', has('잘 봤습니다.'))
hideKeyboard()
shot('a05_댓글')
tap(comment.resourceId)
waitFor('비밀번호 창이 뜬다', () => byId('pw-input'))
orca('type', WRONG)
tap('pw-ok')
waitFor('창 안에 거절 문구가 뜬다', () => has('비밀번호가 맞지 않습니다'))
ok('틀린 비밀번호로는 댓글이 안 지워지고 창에 이유가 뜬다', Boolean(byId('pw-input')))
shot('a06_비밀번호_창')
fill('pw-input', RIGHT)
tap('pw-ok')
waitFor('댓글이 지워진다', () => !byId('pw-input') && !has('잘 봤습니다.'))
ok('맞는 비밀번호로 댓글이 지워진다', true)

// ---------- 검색 ----------
orca('button', 'back')
waitFor('목록으로 돌아온다', () => byId('search-input'))
top()
fill('search-input', '고침')
tap('search-button')
waitFor('검색 결과가 뜬다', () => byId('search-clear') && has(TITLE + ' 고침'))
ok('검색하면 그 글이 나온다', true)
hideKeyboard()
shot('a07_검색')
fill('search-input', 'zzz-not-here')
tap('search-button')
waitFor('없는 낱말의 결과가 뜬다', () => has('찾는 서비스가 없습니다'))
ok("없는 낱말은 '찾는 서비스가 없습니다'로 답한다", true)
tap('search-clear')
const item = waitFor('전체 목록이 다시 뜬다', () => screen().find((n) => n.resourceId?.startsWith('post-') && n.contentDesc?.includes(TITLE)))

// ---------- 글 지우기 ----------
tap(item.resourceId)
waitFor('글 화면이 뜬다', () => byId('post-title'))
tap('delete-post')
waitFor('비밀번호 창이 뜬다', () => byId('pw-input'))
tap('pw-cancel')
ok('취소하면 글이 그대로다', !byId('pw-input') && byId('post-title')?.text === TITLE + ' 고침')
tap('delete-post')
waitFor('비밀번호 창이 뜬다', () => byId('pw-input'))
orca('type', WRONG)
tap('pw-ok')
waitFor('창 안에 거절 문구가 뜬다', () => has('비밀번호가 맞지 않습니다'))
ok('틀린 비밀번호로는 글이 안 지워진다', true)
fill('pw-input', RIGHT)
tap('pw-ok')
waitFor('목록으로 돌아온다', () => byId('new-post') && !byId('pw-input'))
sleep(1500)
ok('맞는 비밀번호로 글이 지워지고 목록에서 사라진다', !has(TITLE))
console.log('결과: 모두 예상대로')
