import { useRouter } from 'expo-router'
import { api } from '../../api'
import PostForm, { EMPTY } from '../../components/PostForm'

export default function NewPostScreen() {
  const router = useRouter()
  return (
    <PostForm
      initial={EMPTY}
      passwordMode="new"
      submitLabel="올리기"
      onCancel={() => router.back()}
      onSubmit={async (fields, password) => {
        const post = await api.createPost(fields, password)
        // 뒤로 가면 글쓰기 화면이 아니라 목록이 나오게, 지금 화면을 새 글 화면으로 바꾼다.
        router.replace(`/posts/${post.id}`)
      }}
    />
  )
}
