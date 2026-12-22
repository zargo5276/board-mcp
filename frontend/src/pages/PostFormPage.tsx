import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { api, errorMessages, type Post, type PostFields } from '../api'
import AgentPrompt from '../components/AgentPrompt'
import { useRules, useTitle } from '../hooks'

const EMPTY: PostFields = { title: '', author: '', description: '', github_url: '', demo_url: '', deploy_url: '' }
// 화면에 놓는 차례. 링크 세 개를 먼저 적고 설명을 길게 쓴다.
const ORDER: (keyof PostFields)[] = ['title', 'author', 'deploy_url', 'github_url', 'demo_url', 'description']

/** 새 글 쓰기와 글 고치기. 주소에 글 번호가 있으면 고치기다. */
export default function PostFormPage() {
  const params = useParams()
  const editId = params.id ? Number(params.id) : null
  const navigate = useNavigate()
  const rules = useRules()
  const [post, setPost] = useState<Post | null>(null)
  const [values, setValues] = useState<PostFields>(EMPTY)
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<string[]>([])
  const [missing, setMissing] = useState('')
  const [busy, setBusy] = useState(false)
  const heading = editId ? '소개 글 수정' : '서비스 소개하기'
  useTitle(heading)

  useEffect(() => {
    setErrors([])
    setPassword('')
    if (!editId) {
      setPost(null)
      setValues(EMPTY)
      return
    }
    api.getPost(editId).then(
      (p) => {
        setPost(p)
        setValues({ title: p.title, author: p.author, description: p.description, github_url: p.github_url, demo_url: p.demo_url, deploy_url: p.deploy_url })
      },
      (e) => setMissing(errorMessages(e).join(' ')),
    )
  }, [editId])

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setErrors([])
    try {
      const saved = editId ? await api.replacePost(editId, values, password) : await api.createPost(values, password)
      navigate(`/posts/${saved.id}`)
    } catch (e) {
      setErrors(errorMessages(e))
      setBusy(false)
      window.scrollTo({ top: 0 })
    }
  }

  if (missing) return <p className="empty">{missing} <Link to="/">목록으로</Link></p>
  if (editId && !post) return <p className="loading">불러오는 중입니다.</p>

  const field = (name: keyof PostFields) => rules.fields.find((f) => f.name === name)!
  const set = (name: keyof PostFields, value: string) => setValues((v) => ({ ...v, [name]: value }))

  return (
    <>
      <h1>{heading}</h1>
      <p className="lead">
        여섯 항목을 모두 적어야 올라갑니다.{!editId && ' 비밀번호는 나중에 이 글을 고치거나 지울 때 씁니다.'}
      </p>

      {!editId && (
        <>
          <AgentPrompt />
          <h2 className="or">직접 적어서 올리기</h2>
        </>
      )}

      {errors.length > 0 && (
        <ul className="error" role="alert">
          {errors.map((e) => <li key={e}>{e}</li>)}
        </ul>
      )}

      <form className="post-form" onSubmit={submit}>
        {ORDER.map((name, index) => {
          const f = field(name)
          const common = { name, required: true, maxLength: f.max_length, value: values[name] }
          return (
            <label key={name}>
              {f.label}
              {f.kind === 'text' ? (
                <textarea {...common} rows={12} onChange={(e) => set(name, e.target.value)} />
              ) : (
                <input {...common} autoFocus={index === 0} type={f.kind === 'line' ? 'text' : 'url'}
                       pattern={f.kind === 'github' ? 'https://github\\.com/.+/.+' : undefined}
                       placeholder={f.kind === 'github' ? 'https://github.com/아이디/저장소' : f.kind === 'url' ? 'https://' : undefined}
                       onChange={(e) => set(name, e.target.value)} />
              )}
              {name === 'demo_url' && <span className="hint">유튜브 주소와 .mp4, .webm 주소는 글 화면에서 바로 재생됩니다.</span>}
            </label>
          )
        })}

        {!editId && (
          <label>
            비밀번호
            <input name="password" type="password" minLength={rules.password.min_length} maxLength={rules.password.max_length} required
                   autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
            <span className="hint">{rules.password.min_length}자 이상. 이 글을 고치거나 지울 때 필요합니다. 잊으면 찾을 수 없습니다.</span>
          </label>
        )}
        {editId && post?.has_password && (
          <label>
            비밀번호
            <input name="password" type="password" maxLength={rules.password.max_length} required autoComplete="off"
                   value={password} onChange={(e) => setPassword(e.target.value)} />
            <span className="hint">글을 올릴 때 정한 비밀번호를 적어야 저장됩니다.</span>
          </label>
        )}

        <div className="actions">
          <button className="button primary" type="submit" disabled={busy}>{editId ? '저장' : '올리기'}</button>
          <Link className="button" to={editId ? `/posts/${editId}` : '/'}>취소</Link>
        </div>
      </form>
    </>
  )
}
