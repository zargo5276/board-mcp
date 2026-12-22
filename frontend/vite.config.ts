import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// 개발할 때는 /api, /llms.txt, /prompt.txt 요청을 PC에서 켠 백엔드로 넘긴다.
// 배포한 곳에서는 vercel.json이 같은 일을 한다.
const backend = process.env.BOARD_API ?? 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    // xfwd: 사람이 연 주소(프론트의 주소)를 백엔드에 알려서, 안내문 속 게시판 주소가 그 주소로 채워지게 한다.
    proxy: Object.fromEntries(['/api', '/llms.txt', '/prompt.txt'].map((path) => [path, { target: backend, xfwd: true }])),
  },
})
