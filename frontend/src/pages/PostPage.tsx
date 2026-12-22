import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { api, ApiError, errorMessages, type Post } from '../api'
import PasswordDialog from '../components/PasswordDialog'
import { useRules, useTitle } from '../hooks'

type Target = { kind: 'post' } | { kind: 'comment'; id: number }

export default function PostPage() {
  const id = Number(useParams().id)
  const navigate = useNavigate()
  const rules = useRules()
  const [post, setPost] = useState<Post | null>(null)
  const [missing, setMissing] = useState('')
  const [asking, setAsking] = useState<Target | null>(null)
  const [author, setAuthor] = useState('')
  const [content, setContent] = useState('')
  const [commentError, setCommentError] = useState('')
  useTitle(post?.title)

  const load = useCallback(() => api.getPost(id).then(setPost), [id])

  useEffect(() => {
    setPost(null)
    setMissing('')
    load().catch((e) => setMissing(errorMessages(e).join(' ')))
  }, [load])

  async function remove(target: Target, password: string) {
    if (target.kind === 'post') {
      await api.deletePost(id, password)
      navigate('/')
    } else {
      await api.deleteComment(target.id, password)
      setAsking(null)
      await load()
    }
  }

  // 비밀번호 없이 올라간 예전 글은 확인만 묻고 지운다.
  function ask(target: Target, message: string) {
    if (post?.has_password) return setAsking(target)
    if (confirm(message)) remove(target, '').catch((e) => alert(errorMessages(e).join(' ')))
  }

  async function addComment(event: FormEvent) {
    event.preventDefault()
    setCommentError('')
    try {
      await api.addComment(id, author, content)
      setContent('')
      await load()
    } catch (e) {
      setCommentError(e instanceof ApiError && e.status === 422 ? '작성자와 내용을 모두 적어 주세요.' : errorMessages(e).join(' '))
    }
  }

  if (missing) return <p className="empty">{missing} <Link to="/">목록으로</Link></p>
  if (!post) return <p className="loading">불러오는 중입니다.</p>

  const links: [string, string][] = [['배포 링크', post.deploy_url], ['깃허브 링크', post.github_url], ['데모 영상', post.demo_url]]

  return (
    <>
      <article className="post">
        <h1>{post.title}</h1>
        <p className="meta">
          저자 {post.author}
          <span className="sep">등록 {post.created_at.slice(0, 16)}</span>
          {post.updated_at !== post.created_at && <span className="sep">수정 {post.updated_at.slice(0, 16)}</span>}
        </p>

        <dl className="links">
          {links.map(([label, url]) => (
            <div key={label} style={{ display: 'contents' }}>
              <dt>{label}</dt>
              <dd>{url ? <a href={url} target="_blank" rel="noopener noreferrer">{url}</a> : <span className="missing">없음</span>}</dd>
            </div>
          ))}
        </dl>

        {post.demo_embed?.kind === 'file' && (
          <div className="video"><video src={post.demo_embed.url} controls preload="metadata" playsInline /></div>
        )}
        {post.demo_embed?.kind === 'youtube' && (
          <div className="video">
            <iframe src={post.demo_embed.url} title={`${post.title} 데모 영상`} loading="lazy" allowFullScreen
                    allow="accelerometer; encrypted-media; gyroscope; picture-in-picture"
                    referrerPolicy="strict-origin-when-cross-origin" />
          </div>
        )}

        <h2>설명</h2>
        <div className="body">{post.description}</div>

        <div className="actions">
          <Link className="button" to="/">목록</Link>
          <Link className="button" to={`/posts/${post.id}/edit`}>수정</Link>
          <button className="button danger" type="button"
                  onClick={() => ask({ kind: 'post' }, '이 소개 글을 지울까요? 댓글도 함께 지워집니다.')}>
            삭제
          </button>
        </div>
      </article>

      <section id="comments" className="comments">
        <h2>댓글 <span className="count">{post.comments.length}</span></h2>

        {post.comments.map((c) => (
          <div className="comment" key={c.id}>
            <p className="meta">{c.author} <span className="sep">{c.created_at.slice(0, 16)}</span></p>
            <div className="body">{c.content}</div>
            <button className="link danger" type="button" onClick={() => ask({ kind: 'comment', id: c.id }, '이 댓글을 지울까요?')}>
              삭제
            </button>
          </div>
        ))}

        {commentError && <p className="error" role="alert">{commentError}</p>}
        <form className="comment-form" onSubmit={addComment}>
          <label>
            작성자
            <input name="author" maxLength={rules.comment.author_max_length} required value={author} onChange={(e) => setAuthor(e.target.value)} />
          </label>
          <label>
            내용
            <textarea name="content" rows={3} maxLength={rules.comment.content_max_length} required value={content}
                      onChange={(e) => setContent(e.target.value)} />
          </label>
          <button className="button primary" type="submit">댓글 달기</button>
        </form>
      </section>

      {asking && (
        <PasswordDialog
          key={asking.kind === 'post' ? 'post' : asking.id}
          message={asking.kind === 'post' ? '이 소개 글을 지울까요? 댓글도 함께 지워집니다.' : '이 댓글을 지울까요?'}
          onConfirm={(password) => remove(asking, password)}
          onClose={() => setAsking(null)}
        />
      )}
    </>
  )
}
