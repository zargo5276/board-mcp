import { useEffect, useState } from 'react'
import { api, DEFAULT_RULES, type Rules } from './api'

/** 브라우저 탭에 보이는 제목을 바꾼다. */
export function useTitle(title?: string) {
  useEffect(() => {
    document.title = title ? `${title} | 웹 서비스 소개 게시판` : '웹 서비스 소개 게시판'
  }, [title])
}

/** 항목 규칙(글자 수 한도 등)을 백엔드에서 읽는다. 읽기 전과 못 읽었을 때는 기본값을 쓴다. 검사는 백엔드가 한다. */
export function useRules(): Rules {
  const [rules, setRules] = useState(DEFAULT_RULES)
  useEffect(() => {
    let alive = true
    api.rules().then((r) => alive && setRules(r), () => {})
    return () => {
      alive = false
    }
  }, [])
  return rules
}
