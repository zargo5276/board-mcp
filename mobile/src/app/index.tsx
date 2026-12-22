import { useFocusEffect, useRouter } from 'expo-router'
import { useCallback, useRef, useState } from 'react'
import { FlatList, Pressable, RefreshControl, StyleSheet, Text, TextInput, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { api, errorMessages, type PostSummary } from '../api'
import AgentCard from '../components/AgentCard'
import { Button, ErrorBox, Notice } from '../components/ui'
import { color } from '../theme'

const PAGE_SIZE = 20

export default function ListScreen() {
  const router = useRouter()
  const insets = useSafeAreaInsets()
  const [posts, setPosts] = useState<PostSummary[] | null>(null)
  const [total, setTotal] = useState(0)
  const [typed, setTyped] = useState('')
  const [q, setQ] = useState('')
  const [errors, setErrors] = useState<string[]>([])
  const [refreshing, setRefreshing] = useState(false)
  const loading = useRef(false)

  const load = useCallback(async (query: string, offset: number) => {
    if (loading.current) return
    loading.current = true
    try {
      const list = await api.listPosts(PAGE_SIZE, offset, query)
      setTotal(list.total)
      setPosts((old) => (offset === 0 ? list.posts : [...(old ?? []), ...list.posts]))
      setErrors([])
    } catch (e) {
      setErrors(errorMessages(e))
    } finally {
      loading.current = false
    }
  }, [])

  // 글을 올리거나 지우고 돌아오면 목록을 다시 읽는다.
  useFocusEffect(useCallback(() => void load(q, 0), [load, q]))

  async function refresh() {
    setRefreshing(true)
    await load(q, 0)
    setRefreshing(false)
  }

  function search() {
    setPosts(null)
    setQ(typed.trim())
  }

  function clear() {
    setTyped('')
    setPosts(null)
    setQ('')
  }

  const header = (
    <View>
      <AgentCard />
      <View style={styles.search}>
        <TextInput style={styles.searchInput} testID="search-input" accessibilityLabel="검색어" placeholder="서비스 이름, 저자, 설명에서 찾기"
                   placeholderTextColor="#9AA0AA" returnKeyType="search" maxLength={100} value={typed} onChangeText={setTyped}
                   onSubmitEditing={search} />
        <Button label="검색" testID="search-button" onPress={search} />
      </View>
      <View style={styles.countRow}>
        <Text style={styles.heading}>소개된 서비스 <Text style={styles.count}>{posts ? total : ''}</Text></Text>
        {q !== '' && (
          <Pressable onPress={clear} accessibilityRole="button" testID="search-clear">
            <Text style={styles.link}>"{q}" 검색 지우기</Text>
          </Pressable>
        )}
      </View>
      <ErrorBox messages={errors} />
    </View>
  )

  return (
    <View style={styles.fill}>
      <FlatList
        data={posts ?? []}
        keyExtractor={(p) => String(p.id)}
        contentContainerStyle={[styles.content, { paddingBottom: insets.bottom + 96 }]}
        ListHeaderComponent={header}
        ListEmptyComponent={
          errors.length > 0 ? undefined : (
            <Notice>{posts === null ? '불러오는 중입니다.' : q ? '찾는 서비스가 없습니다.' : '아직 소개된 서비스가 없습니다.'}</Notice>
          )
        }
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} />}
        onEndReachedThreshold={0.4}
        onEndReached={() => posts && posts.length < total && load(q, posts.length)}
        keyboardShouldPersistTaps="handled"
        renderItem={({ item }) => (
          <Pressable testID={`post-${item.id}`} accessibilityRole="button" onPress={() => router.push(`/posts/${item.id}`)}
                     style={({ pressed }) => [styles.item, pressed && styles.pressed]}>
            <Text style={styles.name}>{item.title}</Text>
            <Text style={styles.by}>{item.author}</Text>
            <Text style={styles.summary} numberOfLines={3}>{item.summary}{item.summary.length >= 120 && '…'}</Text>
            <Text style={styles.foot}>
              {item.created_at.slice(0, 10)}
              {item.comment_count > 0 && `   댓글 ${item.comment_count}`}
              {item.demo_embed && '   영상 바로 보기'}
            </Text>
          </Pressable>
        )}
      />
      <View style={[styles.bar, { paddingBottom: insets.bottom + 12 }]}>
        <Button label="서비스 소개하기" kind="primary" testID="new-post" onPress={() => router.push('/posts/new')} />
      </View>
    </View>
  )
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: color.bg },
  content: { padding: 20 },
  search: { flexDirection: 'row', gap: 8, marginBottom: 20 },
  searchInput: {
    flex: 1,
    minHeight: 44,
    paddingHorizontal: 12,
    borderWidth: 1.5,
    borderColor: color.line,
    borderRadius: 6,
    color: color.ink,
    fontSize: 16,
  },
  countRow: { flexDirection: 'row', alignItems: 'baseline', justifyContent: 'space-between', paddingBottom: 12, borderBottomWidth: 1.5, borderBottomColor: color.line },
  heading: { color: color.ink, fontSize: 22, fontWeight: '700' },
  count: { color: color.dim, fontSize: 16, fontWeight: '400' },
  link: { color: color.accent, fontSize: 14, fontWeight: '600' },
  item: { paddingVertical: 20, borderBottomWidth: 1, borderBottomColor: color.line },
  pressed: { opacity: 0.6 },
  name: { color: color.ink, fontSize: 19, fontWeight: '700', lineHeight: 26 },
  by: { marginTop: 2, color: color.dim, fontSize: 14 },
  summary: { marginTop: 8, color: color.ink, fontSize: 15, lineHeight: 23 },
  foot: { marginTop: 10, color: color.dim, fontSize: 13 },
  bar: { position: 'absolute', left: 0, right: 0, bottom: 0, paddingHorizontal: 20, paddingTop: 12, backgroundColor: color.bg, borderTopWidth: 1, borderTopColor: color.line },
})
