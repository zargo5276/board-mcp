import { useLocalSearchParams, useRouter } from 'expo-router'
import { useEffect, useState } from 'react'
import { api, errorMessages, type Post } from '../../../api'
import PostForm from '../../../components/PostForm'
import { Notice } from '../../../components/ui'

export default function EditPostScreen() {
  const id = Number(useLocalSearchParams<{ id: string }>().id)
  const router = useRouter()
  const [post, setPost] = useState<Post | null>(null)
  const [missing, setMissing] = useState('')

  useEffect(() => {
    api.getPost(id).then(setPost, (e) => setMissing(errorMessages(e).join(' ')))
  }, [id])

  if (missing) return <Notice>{missing}</Notice>
  if (!post) return <Notice>불러오는 중입니다.</Notice>

  return (
    <PostForm
      initial={{ title: post.title, author: post.author, description: post.description, github_url: post.github_url, demo_url: post.demo_url, deploy_url: post.deploy_url }}
      passwordMode={post.has_password ? 'edit' : 'open'}
      submitLabel="저장"
      onCancel={() => router.back()}
      onSubmit={async (fields, password) => {
        await api.replacePost(id, fields, password)
        router.back()
      }}
    />
  )
}
