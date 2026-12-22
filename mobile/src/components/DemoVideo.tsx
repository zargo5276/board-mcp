import { useVideoPlayer, VideoView } from 'expo-video'
import { StyleSheet, View } from 'react-native'
import { WebView } from 'react-native-webview'
import { SITE, type Embed } from '../api'
import { color } from '../theme'

function FileVideo({ url }: { url: string }) {
  const player = useVideoPlayer(url)
  return <VideoView style={styles.fill} player={player} nativeControls contentFit="contain" fullscreenOptions={{ enable: true }} />
}

/** 데모 영상을 글 화면에서 바로 튼다. 틀 수 있는지는 백엔드가 demo_embed로 알려 준다. */
export default function DemoVideo({ embed }: { embed: Embed }) {
  return (
    <View style={styles.frame} testID="demo-video">
      {embed.kind === 'file' ? (
        <FileVideo url={embed.url} />
      ) : (
        // 유튜브는 어디에 끼워 넣었는지(Referer)를 알려 주지 않으면 재생을 막는다.
        <WebView style={styles.fill} source={{ uri: embed.url, headers: { Referer: SITE } }} allowsFullscreenVideo
                 mediaPlaybackRequiresUserAction />
      )}
    </View>
  )
}

const styles = StyleSheet.create({
  frame: { width: '100%', aspectRatio: 16 / 9, marginBottom: 24, borderRadius: 12, overflow: 'hidden', backgroundColor: color.night },
  fill: { flex: 1, backgroundColor: color.night },
})
