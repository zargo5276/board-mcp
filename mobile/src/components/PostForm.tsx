import { useRef, useState, type ComponentRef } from 'react'
import { KeyboardAvoidingView, ScrollView, StyleSheet, Text, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { errorMessages, type PostFields } from '../api'
import { color } from '../theme'
import { Button, ErrorBox, Field } from './ui'

type Props = {
  initial: PostFields
  /** new: 비밀번호를 새로 정한다. edit: 올릴 때 정한 비밀번호를 묻는다. open: 비밀번호 없이 올라간 예전 글. */
  passwordMode: 'new' | 'edit' | 'open'
  submitLabel: string
  onSubmit: (fields: PostFields, password: string) => Promise<void>
  onCancel: () => void
}

export const EMPTY: PostFields = { title: '', author: '', description: '', github_url: '', demo_url: '', deploy_url: '' }

/** 새 글 쓰기와 글 고치기가 함께 쓰는 입력 화면. 항목 검사는 백엔드가 하고, 걸린 이유를 위에 보인다. */
export default function PostForm({ initial, passwordMode, submitLabel, onSubmit, onCancel }: Props) {
  const insets = useSafeAreaInsets()
  const [values, setValues] = useState(initial)
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<string[]>([])
  const [busy, setBusy] = useState(false)
  const scroll = useRef<ComponentRef<typeof ScrollView>>(null)
  const set = (name: keyof PostFields) => (text: string) => setValues((v) => ({ ...v, [name]: text }))
  const url = { autoCapitalize: 'none', autoCorrect: false, keyboardType: 'url', maxLength: 500 } as const

  async function submit() {
    setBusy(true)
    setErrors([])
    try {
      await onSubmit(values, password)
    } catch (e) {
      setErrors(errorMessages(e))
      setBusy(false)
      scroll.current?.scrollTo({ y: 0 })
    }
  }

  return (
    <KeyboardAvoidingView behavior="padding" style={styles.fill} keyboardVerticalOffset={88}>
      <ScrollView ref={scroll} keyboardShouldPersistTaps="handled" contentContainerStyle={[styles.content, { paddingBottom: insets.bottom + 32 }]}>
        <Text style={styles.lead}>
          여섯 항목을 모두 적어야 올라갑니다.{passwordMode === 'new' && ' 비밀번호는 나중에 이 글을 고치거나 지울 때 씁니다.'}
        </Text>
        <ErrorBox messages={errors} />

        <Field label="서비스 이름" testID="f-title" maxLength={200} value={values.title} onChangeText={set('title')} />
        <Field label="저자" testID="f-author" maxLength={50} value={values.author} onChangeText={set('author')} />
        <Field label="배포 링크" testID="f-deploy" placeholder="https://" {...url} value={values.deploy_url} onChangeText={set('deploy_url')} />
        <Field label="깃허브 링크" testID="f-github" placeholder="https://github.com/아이디/저장소" {...url} value={values.github_url}
               onChangeText={set('github_url')} />
        <Field label="데모 영상 링크" testID="f-demo" placeholder="https://" {...url} value={values.demo_url} onChangeText={set('demo_url')}
               hint="유튜브 주소와 .mp4, .webm 주소는 글 화면에서 바로 재생됩니다." />
        <Field label="설명" testID="f-description" multiline maxLength={10000} value={values.description} onChangeText={set('description')} />
        {passwordMode !== 'open' && (
          <Field label="비밀번호" testID="f-password" secureTextEntry autoCapitalize="none" maxLength={100} value={password}
                 onChangeText={setPassword}
                 hint={passwordMode === 'new'
                   ? '4자 이상. 이 글을 고치거나 지울 때 필요합니다. 잊으면 찾을 수 없습니다.'
                   : '글을 올릴 때 정한 비밀번호를 적어야 저장됩니다.'} />
        )}

        <View style={styles.actions}>
          <Button label={submitLabel} kind="primary" testID="f-submit" disabled={busy} onPress={submit} />
          <Button label="취소" onPress={onCancel} />
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  )
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: color.bg },
  content: { padding: 20 },
  lead: { marginBottom: 20, color: color.dim, fontSize: 15, lineHeight: 23 },
  actions: { flexDirection: 'row', gap: 8, marginTop: 8 },
})
