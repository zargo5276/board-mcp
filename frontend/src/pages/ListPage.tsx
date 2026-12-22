import { useEffect, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import { api, errorMessages, type PostList } from '../api'
import AgentPrompt from '../components/AgentPrompt'
import { useTitle } from '../hooks'

const PAGE_SIZE = 10

export default function ListPage() {
  const [params, setParams] = useSearchParams()
  const q = params.get('q') ?? ''
  const page = Math.max(1, Number(params.get('page')) || 1)
  const [data, setData] = useState<PostList | null>(null)
  const [error, setError] = useState('')
  const [typed, setTyped] = useState(q)
  useTitle()

  useEffect(() => setTyped(q), [q])

  useEffect(() => {
    let alive = true
    setError('')
    api.listPosts(PAGE_SIZE, (page - 1) * PAGE_SIZE, q).then(
      (list) => alive && setData(list),
      (e) => alive && setError(errorMessages(e).join(' ')),
    )
    return () => {
      alive = false
    }
  }, [q, page])

  function search(event: FormEvent) {
    event.preventDefault()
    setParams(typed.trim() ? { q: typed.trim() } : {})
  }

  const pages = data ? Math.ceil(data.total / PAGE_SIZE) : 0

  return (
    <>
      <AgentPrompt />
      <h1>소개된 서비스 {data && <span className="count">{data.total}</span>}</h1>

      <form className="search" role="search" onSubmit={search}>
        <input type="search" name="q" aria-label="검색어" placeholder="서비스 이름, 저자, 설명에서 찾기" maxLength={100}
               value={typed} onChange={(e) => setTyped(e.target.value)} />
        <button className="button" type="submit">검색</button>
      </form>
      {q && <p className="searched">"{q}"(으)로 찾은 결과입니다.<Link to="/">전체 보기</Link></p>}

      {error && <p className="error" role="alert">{error}</p>}
      {!data && !error && <p className="loading">불러오는 중입니다.</p>}

      {data && data.posts.length > 0 && (
        <ul className="services">
          {data.posts.map((p) => (
            <li key={p.id}>
              <div className="head">
                <Link className="name" to={`/posts/${p.id}`}>{p.title}</Link>
                <span className="by">{p.author}</span>
              </div>
              <p className="summary">{p.summary}{p.summary.length >= 120 && '…'}</p>
              <p className="foot">
                <a href={p.deploy_url} target="_blank" rel="noopener noreferrer">배포</a>
                <a href={p.github_url} target="_blank" rel="noopener noreferrer">깃허브</a>
                <a href={p.demo_url} target="_blank" rel="noopener noreferrer">데모 영상</a>
                <span className="date">{p.created_at.slice(0, 10)}</span>
                {p.comment_count > 0 && <span className="date">댓글 {p.comment_count}</span>}
              </p>
            </li>
          ))}
        </ul>
      )}

      {pages > 1 && (
        <nav className="pages" aria-label="쪽 이동">
          {Array.from({ length: pages }, (_, i) => i + 1).map((n) =>
            n === page ? (
              <strong key={n} aria-current="page">{n}</strong>
            ) : (
              <Link key={n} to={`/?${new URLSearchParams({ ...(q && { q }), page: String(n) })}`}>{n}</Link>
            ),
          )}
        </nav>
      )}

      {data && data.posts.length === 0 && (
        <p className="empty">
          {q ? '찾는 서비스가 없습니다.' : <>아직 소개된 서비스가 없습니다. <Link to="/posts/new">첫 서비스를 소개해 보세요.</Link></>}
        </p>
      )}
    </>
  )
}
