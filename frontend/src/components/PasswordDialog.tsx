import { useEffect, useRef, useState, type FormEvent } from 'react'
import { errorMessages } from '../api'

type Props = {
  message: string
  /** 비밀번호를 받아 지우기를 해 본다. 실패하면 던진 오류의 문장을 창 안에 보인다. */
  onConfirm: (password: string) => Promise<void>
  onClose: () => void
}

/** 지우기 전에 글 비밀번호를 묻는 창. */
export default function PasswordDialog({ message, onConfirm, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    // 닫는 일은 여기서 하지 않는다. 창이 화면에서 빠지면 함께 사라지고, 여기서 닫으면 닫힘 신호가 한 번 더 가서 창이 바로 없어진다.
    const element = dialog.current!
    if (!element.open) element.showModal()
  }, [])

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await onConfirm(password)
    } catch (e) {
      setError(errorMessages(e).join(' '))
      setBusy(false)
    }
  }

  return (
    <dialog id="pw-dialog" className="pw-dialog" ref={dialog} onClose={onClose}>
      <form onSubmit={submit}>
        <p id="pw-message">{message}</p>
        {error && <p className="error" role="alert">{error}</p>}
        <label>
          글 비밀번호
          <input id="pw-input" type="password" maxLength={100} required autoComplete="off" autoFocus
                 value={password} onChange={(e) => setPassword(e.target.value)} />
          <span className="hint">이 글을 올릴 때 정한 비밀번호입니다.</span>
        </label>
        <div className="actions">
          <button className="button danger" type="submit" disabled={busy}>지우기</button>
          <button className="button" type="button" id="pw-cancel" onClick={onClose}>취소</button>
        </div>
      </form>
    </dialog>
  )
}
