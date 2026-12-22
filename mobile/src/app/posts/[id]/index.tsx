import { Stack, useFocusEffect, useLocalSearchParams, useRouter } from 'expo-router'
import { useCallback, useState } from 'react'
import { Alert, KeyboardAvoidingView, Linking, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { api, errorMessages, type Post } from '../../../api'
import DemoVideo from '../../../components/DemoVideo'
import PasswordModal from '../../../components/PasswordModal'
import { Button, ErrorBox, Field, Notice } from '../../../components/ui'
import { color } from '../../../theme'

type Target = { kind: 'post' } | { kind: 'comment'; id: number }

const MESSAGE = { post: '이 소개 글을 지울까요? 댓글도 함께 지워집니다.', comment: '이 댓글을 지울까요?' }

export default function PostScreen() {
  const id = Number(useLocalSearchParams<{ id: string }>().id)
  const router = useRouter()
  const insets = useSafeAreaInsets()
  const [post, setPost] = useState<Post | null>(null)
  const [missing, setMissing] = useState('')
  const [asking, setAsking] = useState<Target | null>(null)
  const [author, setAuthor] = useState('')
  const [content, setContent] = useState('')
  const [commentErrors, setCommentErrors] = useState<string[]>([])

  const load = useCallback(() => api.getPost(id).then(setPost), [id])

  // 고치고 돌아오면 다시 읽는다.
  useFocusEffect(useCallback(() => void load().catch((e) => setMissing(errorMessages(e).join(' '))), [load]))

  async function remove(target: Target, password: string) {
    if (target.kind === 'post') {
      await api.deletePost(id, password)
      setAsking(null)
      router.back()
    } else {
      await api.deleteComment(target.id, password)
      setAsking(null)
      await load()
    }
  }

  // 비밀번호 없이 올라간 예전 글은 확인만 묻고 지운다.
  function ask(target: Target) {
    if (post?.has_password) return setAsking(target)
    Alert.alert('지우기', MESSAGE[target.kind], [
      { text: '취소', style: 'cancel' },
      { text: '지우기', style: 'destructive', onPress: () => remove(target, '').catch((e) => Alert.alert('지우지 못했습니다', errorMessages(e).join(' '))) },
    ])
  }

  async function addComment() {
    if (!author.trim() || !content.trim()) return setCommentErrors(['작성자와 내용을 모두 적어 주세요.'])
    setCommentErrors([])
    try {
      await api.addComment(id, author, content)
      setContent('')
      await load()
    } catch (e) {
      setCommentErrors(errorMessages(e))
    }
  }

  if (missing) return <Notice>{missing}</Notice>
  if (!post) return <Notice>불러오는 중입니다.</Notice>

  const links: [string, string][] = [['배포 링크', post.deploy_url], ['깃허브 링크', post.github_url], ['데모 영상', post.demo_url]]

  return (
    <KeyboardAvoidingView behavior="padding" style={styles.fill} keyboardVerticalOffset={88}>
      <Stack.Screen options={{ title: post.title }} />
      <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={[styles.content, { paddingBottom: insets.bottom + 32 }]}>
        <Text style={styles.title} testID="post-title">{post.title}</Text>
        <Text style={styles.meta}>
          저자 {post.author}{'   '}등록 {post.created_at.slice(0, 16)}
          {post.updated_at !== post.created_at && `   수정 ${post.updated_at.slice(0, 16)}`}
        </Text>

        <View style={styles.links}>
          {links.map(([label, url]) => (
            <View key={label} style={styles.linkRow}>
              <Text style={styles.linkLabel}>{label}</Text>
              <Pressable accessibilityRole="link" onPress={() => Linking.openURL(url)}>
                <Text style={styles.link}>{url}</Text>
              </Pressable>
            </View>
          ))}
        </View>

        {post.demo_embed && <DemoVideo embed={post.demo_embed} />}

        <Text style={styles.section}>설명</Text>
        <Text style={styles.body} selectable>{post.description}</Text>

        <View style={styles.actions}>
          <Button label="수정" testID="edit-post" onPress={() => router.push(`/posts/${post.id}/edit`)} />
          <Button label="삭제" kind="danger" testID="delete-post" onPress={() => ask({ kind: 'post' })} />
        </View>

        <View style={styles.comments}>
          <Text style={styles.section}>댓글 <Text style={styles.count}>{post.comments.length}</Text></Text>
          {post.comments.map((c) => (
            <View key={c.id} style={styles.comment} testID={`comment-${c.id}`}>
              <Text style={styles.commentMeta}>{c.author}{'   '}{c.created_at.slice(0, 16)}</Text>
              <Text style={styles.commentBody}>{c.content}</Text>
              <Pressable accessibilityRole="button" accessibilityLabel="댓글 삭제" testID={`delete-comment-${c.id}`} hitSlop={8}
                         onPress={() => ask({ kind: 'comment', id: c.id })}>
                <Text style={styles.remove}>삭제</Text>
              </Pressable>
            </View>
          ))}

          <View style={styles.commentForm}>
            <ErrorBox messages={commentErrors} />
            <Field label="작성자" testID="c-author" maxLength={50} value={author} onChangeText={setAuthor} />
            <Field label="내용" testID="c-content" multiline maxLength={2000} style={styles.commentInput} value={content} onChangeText={setContent} />
            <View style={styles.actions}>
              <Button label="댓글 달기" kind="primary" testID="c-submit" onPress={addComment} />
            </View>
          </View>
        </View>
      </ScrollView>

      {asking && (
        <PasswordModal message={MESSAGE[asking.kind]} onConfirm={(password) => remove(asking, password)} onClose={() => setAsking(null)} />
      )}
    </KeyboardAvoidingView>
  )
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: color.bg },
  content: { padding: 20 },
  title: { color: color.ink, fontSize: 26, fontWeight: '700', lineHeight: 34 },
  meta: { marginTop: 8, paddingBottom: 16, marginBottom: 20, color: color.dim, fontSize: 14, lineHeight: 21, borderBottomWidth: 1, borderBottomColor: color.line },
  links: { marginBottom: 24, padding: 16, borderRadius: 12, backgroundColor: color.layer, gap: 12 },
  linkRow: { gap: 2 },
  linkLabel: { color: color.dim, fontSize: 13, fontWeight: '600' },
  link: { color: color.accent, fontSize: 15, lineHeight: 22 },
  section: { marginBottom: 12, color: color.ink, fontSize: 18, fontWeight: '700' },
  count: { color: color.dim, fontSize: 14, fontWeight: '400' },
  body: { marginBottom: 24, color: color.ink, fontSize: 16, lineHeight: 26 },
  actions: { flexDirection: 'row', gap: 8 },
  comments: { marginTop: 32, padding: 16, borderRadius: 12, backgroundColor: color.layer },
  comment: { paddingVertical: 12, borderBottomWidth: 1, borderBottomColor: color.line },
  commentMeta: { color: color.dim, fontSize: 13 },
  commentBody: { marginTop: 4, color: color.ink, fontSize: 15, lineHeight: 23 },
  remove: { marginTop: 6, color: color.danger, fontSize: 13 },
  commentForm: { marginTop: 16 },
  commentInput: { minHeight: 88 },
})
