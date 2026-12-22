import { useEffect, useRef, useState } from 'react'
import { api } from '../api'

/** 코딩 에이전트에 붙여 넣을 글과 복사 버튼. 글은 백엔드의 /prompt.txt에서 온다. */
export default function AgentPrompt() {
  const [prompt, setPrompt] = useState('')
  const [label, setLabel] = useState('프롬프트 복사')
  const pre = useRef<HTMLPreElement>(null)

  useEffect(() => {
    let alive = true
    api.prompt().then((text) => alive && setPrompt(text.trim()), () => alive && setPrompt('프롬프트를 불러오지 못했습니다. llms.txt를 직접 열어 주세요.'))
    return () => {
      alive = false
    }
  }, [])

  async function copy() {
    try {
      await navigator.clipboard.writeText(prompt)
    } catch {
      // 클립보드 권한이 없는 브라우저: 글을 선택해 두고 직접 복사하게 한다
      const range = document.createRange()
      range.selectNodeContents(pre.current!)
      getSelection()?.removeAllRanges()
      getSelection()?.addRange(range)
      setLabel('Ctrl+C로 복사하세요')
      return
    }
    setLabel('복사했습니다')
    setTimeout(() => setLabel('프롬프트 복사'), 2000)
  }

  return (
    <section className="agent" aria-labelledby="agent-title">
      <div className="agent-head">
        <div>
          <h2 id="agent-title">코딩 에이전트에게 맡기기</h2>
          <p>
            Claude Code, Codex, Cursor 같은 에이전트에 아래 글을 붙여 넣으세요. 에이전트가 프로젝트를 읽고 여섯 항목을 채웁니다. 데모 영상이
            없으면 배포된 서비스를 직접 녹화하거나, 여러분이 조작하면서 녹화할 수 있게 준비합니다.
          </p>
        </div>
        <div className="agent-actions">
          <button className="button primary" type="button" id="copy-prompt" onClick={copy} disabled={!prompt}>
            {label}
          </button>
          <a href="/llms.txt" target="_blank" rel="noopener">llms.txt 보기</a>
        </div>
      </div>
      <pre id="agent-prompt" ref={pre} tabIndex={0}>{prompt}</pre>
    </section>
  )
}
