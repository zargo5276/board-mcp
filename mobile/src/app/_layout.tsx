import { Stack } from 'expo-router'
import { StatusBar } from 'expo-status-bar'
import { color } from '../theme'

export default function Layout() {
  return (
    <>
      <StatusBar style="dark" />
      <Stack
        screenOptions={{
          headerStyle: { backgroundColor: color.bg },
          headerTintColor: color.ink,
          headerTitleStyle: { fontWeight: '700' },
          headerBackButtonDisplayMode: 'minimal',
          contentStyle: { backgroundColor: color.bg },
        }}
      >
        <Stack.Screen name="index" options={{ title: '웹 서비스 소개 게시판' }} />
        <Stack.Screen name="posts/new" options={{ title: '서비스 소개하기' }} />
        <Stack.Screen name="posts/[id]/index" options={{ title: '소개 글' }} />
        <Stack.Screen name="posts/[id]/edit" options={{ title: '소개 글 수정' }} />
      </Stack>
    </>
  )
}
