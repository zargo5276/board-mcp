import * as Clipboard from 'expo-clipboard'
import { useEffect, useState } from 'react'
import { StyleSheet, Text, View } from 'react-native'
import { api } from '../api'
import { color } from '../theme'
import { Button } from './ui'

/** 코딩 에이전트에 붙여 넣을 글을 복사하는 칸. 글은 백엔드의 /prompt.txt에서 온다. */
export default function AgentCard() {
  const [prompt, setPrompt] = useState('')
  const [label, setLabel] = useState('프롬프트 복사')

  useEffect(() => {
    let alive = true
    api.prompt().then((text) => alive && setPrompt(text), () => {})
    return () => {
      alive = false
    }
  }, [])

  async function copy() {
    await Clipboard.setStringAsync(prompt)
    setLabel('복사했습니다')
    setTimeout(() => setLabel('프롬프트 복사'), 2000)
  }

  return (
    <View style={styles.card}>
      <Text style={styles.title}>코딩 에이전트에게 맡기기</Text>
      <Text style={styles.body}>
        Claude Code, Codex, Cursor 같은 에이전트에 붙여 넣을 글을 복사합니다. 에이전트가 프로젝트를 읽고 여섯 항목을 채워 올립니다.
      </Text>
      <Button label={label} kind="primary" testID="copy-prompt" disabled={!prompt} onPress={copy} />
    </View>
  )
}

const styles = StyleSheet.create({
  card: { marginBottom: 24, padding: 16, borderRadius: 12, backgroundColor: color.layer, gap: 12 },
  title: { color: color.ink, fontSize: 17, fontWeight: '700' },
  body: { color: color.dim, fontSize: 14, lineHeight: 21 },
})
