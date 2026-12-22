// 백엔드 API를 부르는 곳. 화면은 여기 있는 함수만 쓴다.

export type Embed = { kind: 'youtube' | 'file'; url: string }

export type PostSummary = {
  id: number
  title: string
  author: string
  summary: string
  github_url: string
  demo_url: string
  deploy_url: string
  created_at: string
  updated_at: string
  comment_count: number
  demo_embed: Embed | null
}

export type PostList = { total: number; limit: number; offset: number; posts: PostSummary[] }

export type Comment = { id: number; author: string; content: string; created_at: string }

export type Post = {
  id: number
  title: string
  author: string
  description: string
  github_url: string
  demo_url: string
  deploy_url: string
  created_at: string
  updated_at: string
  has_password: boolean
  demo_embed: Embed | null
  comments: Comment[]
}

export type PostFields = Pick<Post, 'title' | 'author' | 'description' | 'github_url' | 'demo_url' | 'deploy_url'>

export type Rules = {
  fields: { name: keyof PostFields; label: string; max_length: number; kind: 'line' | 'text' | 'github' | 'url' }[]
  password: { min_length: number; max_length: number }
  comment: { author_max_length: number; content_max_length: number }
}

/** 백엔드가 거절했을 때. messages는 사람에게 그대로 보여 줄 한국어 문장들이다. */
export class ApiError extends Error {
  status: number
  messages: string[]

  constructor(status: number, messages: string[]) {
    super(messages.join(' '))
    this.status = status
    this.messages = messages
  }
}

// 다른 주소의 백엔드를 쓰려면 VITE_API_BASE에 그 주소를 넣고 빌드한다. 비우면 화면과 같은 주소다.
const BASE = (import.meta.env.VITE_API_BASE ?? '').replace(/\/$/, '')

function messagesOf(detail: unknown, status: number): string[] {
  if (typeof detail === 'string') return [detail]
  if (Array.isArray(detail)) {
    // 꼴 검사에 걸리면 {loc, msg} 묶음이, 항목 검사에 걸리면 한국어 문장이 온다.
    return detail.map((d) => (typeof d === 'string' ? d : `${(d.loc ?? []).slice(1).join('.')}: ${d.msg}`))
  }
  return [`게시판이 요청을 받아들이지 않았습니다 (${status}).`]
}

async function call<T>(method: string, path: string, options: { body?: unknown; password?: string } = {}): Promise<T> {
  const headers: Record<string, string> = {}
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'
  // 머리말에는 영어와 숫자만 실을 수 있어서 %XX 꼴로 바꿔 보낸다.
  if (options.password !== undefined) headers['X-Post-Password'] = encodeURIComponent(options.password)

  let response: Response
  try {
    response = await fetch(BASE + path, {
      method,
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    })
  } catch {
    throw new ApiError(0, ['게시판에 연결하지 못했습니다. 잠시 뒤에 다시 해 주세요.'])
  }
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new ApiError(response.status, messagesOf(data?.detail, response.status))
  return data as T
}

export const api = {
  rules: () => call<Rules>('GET', '/api/rules'),
  listPosts: (limit: number, offset: number, q: string) =>
    call<PostList>('GET', `/api/posts?${new URLSearchParams({ limit: String(limit), offset: String(offset), q })}`),
  getPost: (id: number) => call<Post>('GET', `/api/posts/${id}`),
  createPost: (fields: PostFields, password: string) => call<Post>('POST', '/api/posts', { body: { ...fields, password } }),
  replacePost: (id: number, fields: PostFields, password: string) =>
    call<Post>('PUT', `/api/posts/${id}`, { body: { ...fields, password } }),
  deletePost: (id: number, password: string) => call<{ deleted: number }>('DELETE', `/api/posts/${id}`, { password }),
  addComment: (postId: number, author: string, content: string) =>
    call<Comment>('POST', `/api/posts/${postId}/comments`, { body: { author, content } }),
  deleteComment: (id: number, password: string) => call<{ deleted: number }>('DELETE', `/api/comments/${id}`, { password }),
  prompt: async () => {
    const response = await fetch(`${BASE}/prompt.txt`)
    if (!response.ok) throw new ApiError(response.status, ['프롬프트를 불러오지 못했습니다.'])
    return response.text()
  },
}

export const DEFAULT_RULES: Rules = {
  fields: [
    { name: 'title', label: '서비스 이름', max_length: 200, kind: 'line' },
    { name: 'author', label: '저자', max_length: 50, kind: 'line' },
    { name: 'description', label: '설명', max_length: 10000, kind: 'text' },
    { name: 'github_url', label: '깃허브 링크', max_length: 500, kind: 'github' },
    { name: 'demo_url', label: '데모 영상 링크', max_length: 500, kind: 'url' },
    { name: 'deploy_url', label: '배포 링크', max_length: 500, kind: 'url' },
  ],
  password: { min_length: 4, max_length: 100 },
  comment: { author_max_length: 50, content_max_length: 2000 },
}

export function errorMessages(error: unknown): string[] {
  return error instanceof ApiError ? error.messages : ['알 수 없는 문제가 생겼습니다. 다시 해 주세요.']
}
