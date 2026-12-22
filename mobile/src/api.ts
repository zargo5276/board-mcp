// 백엔드 API를 부르는 곳. 웹 프론트의 src/api.ts와 같은 주소, 같은 꼴을 쓴다.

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

// 기본은 배포한 게시판이다. PC에서 켠 백엔드를 쓰려면 EXPO_PUBLIC_API_URL에 그 주소를 넣고 앱을 켠다.
// 안드로이드 에뮬레이터 안에서 PC는 10.0.2.2다. 예: EXPO_PUBLIC_API_URL=http://10.0.2.2:8000
export const SITE = (process.env.EXPO_PUBLIC_API_URL ?? 'https://board-mcp-blush.vercel.app').replace(/\/$/, '')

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
    response = await fetch(SITE + path, {
      method,
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    })
  } catch {
    throw new ApiError(0, ['게시판에 연결하지 못했습니다. 인터넷 연결을 확인하고 다시 해 주세요.'])
  }
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new ApiError(response.status, messagesOf(data?.detail, response.status))
  return data as T
}

export const api = {
  listPosts: (limit: number, offset: number, q: string) =>
    call<PostList>('GET', `/api/posts?limit=${limit}&offset=${offset}&q=${encodeURIComponent(q)}`),
  getPost: (id: number) => call<Post>('GET', `/api/posts/${id}`),
  createPost: (fields: PostFields, password: string) => call<Post>('POST', '/api/posts', { body: { ...fields, password } }),
  replacePost: (id: number, fields: PostFields, password: string) =>
    call<Post>('PUT', `/api/posts/${id}`, { body: { ...fields, password } }),
  deletePost: (id: number, password: string) => call<{ deleted: number }>('DELETE', `/api/posts/${id}`, { password }),
  addComment: (postId: number, author: string, content: string) =>
    call<Comment>('POST', `/api/posts/${postId}/comments`, { body: { author, content } }),
  deleteComment: (id: number, password: string) => call<{ deleted: number }>('DELETE', `/api/comments/${id}`, { password }),
  prompt: async () => {
    const response = await fetch(`${SITE}/prompt.txt`)
    if (!response.ok) throw new ApiError(response.status, ['프롬프트를 불러오지 못했습니다.'])
    return (await response.text()).trim()
  },
}

export function errorMessages(error: unknown): string[] {
  return error instanceof ApiError ? error.messages : ['알 수 없는 문제가 생겼습니다. 다시 해 주세요.']
}
