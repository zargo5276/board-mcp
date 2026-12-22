import { useState } from 'react'
import { KeyboardAvoidingView, Modal, StyleSheet, Text, View } from 'react-native'
import { errorMessages } from '../api'
import { color } from '../theme'
import { Button, ErrorBox, Field } from './ui'

type Props = {
  message: string
  /** 비밀번호를 받아 지우기를 해 본다. 실패하면 던진 오류의 문장을 창 안에 보인다. */
  onConfirm: (password: string) => Promise<void>
  onClose: () => void
}

/** 지우기 전에 글 비밀번호를 묻는 창. */
export default function PasswordModal({ message, onConfirm, onClose }: Props) {
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<string[]>([])
  const [busy, setBusy] = useState(false)

  async function submit() {
    if (!password) return setErrors(['글 비밀번호를 적어 주세요.'])
    setBusy(true)
    setErrors([])
    try {
      await onConfirm(password)
    } catch (e) {
      setErrors(errorMessages(e))
      setBusy(false)
    }
  }

  return (
    <Modal transparent animationType="fade" onRequestClose={onClose}>
      <KeyboardAvoidingView behavior="padding" style={styles.backdrop}>
        <View style={styles.box}>
          <Text style={styles.message}>{message}</Text>
          <ErrorBox messages={errors} />
          <Field label="글 비밀번호" hint="이 글을 올릴 때 정한 비밀번호입니다." testID="pw-input" secureTextEntry autoFocus
                 maxLength={100} value={password} onChangeText={setPassword} onSubmitEditing={submit} />
          <View style={styles.actions}>
            <Button label="지우기" kind="danger" testID="pw-ok" disabled={busy} onPress={submit} />
            <Button label="취소" testID="pw-cancel" onPress={onClose} />
          </View>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  )
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, justifyContent: 'center', padding: 24, backgroundColor: 'rgba(27, 34, 51, 0.45)' },
  box: { padding: 24, borderRadius: 12, backgroundColor: color.bg },
  message: { marginBottom: 16, color: color.ink, fontSize: 17, fontWeight: '700', lineHeight: 25 },
  actions: { flexDirection: 'row', gap: 8 },
})
