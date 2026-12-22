# 휴대폰 앱

[웹 서비스 소개 게시판](https://board-mcp-blush.vercel.app)의 휴대폰 앱입니다. Expo(리액트 네이티브)로 만들었고, 웹 화면과 같은 백엔드 API를 씁니다.

할 수 있는 일은 웹 화면과 같습니다. 소개된 서비스 목록과 검색, 글 읽기(데모 영상 재생), 글 올리기, 비밀번호로 고치기와 지우기, 댓글 달기와 지우기, 에이전트에 붙여 넣을 프롬프트 복사.

| 파일 | 하는 일 |
|---|---|
| `src/api.ts` | 백엔드 API를 부르는 곳. 화면은 여기 있는 함수만 씁니다 |
| `src/app/index.tsx` | 목록과 검색 |
| `src/app/posts/[id]/index.tsx` | 글 하나, 댓글 |
| `src/app/posts/new.tsx`, `src/app/posts/[id]/edit.tsx` | 글 올리기, 고치기 (`src/components/PostForm.tsx`를 함께 씁니다) |
| `src/components/` | 버튼과 입력 칸, 비밀번호 창, 영상, 프롬프트 복사 칸 |

## 가상 휴대폰에서 켜기

필요한 것: [Node.js](https://nodejs.org/), 안드로이드 스튜디오(안드로이드 SDK와 가상 휴대폰 하나). 앱은 Expo Go 안에서 열립니다. Expo Go는 처음 켤 때 가상 휴대폰에 저절로 설치됩니다.

1. 가상 휴대폰을 켭니다. Orca를 쓰면 `orca emulator devices`로 이름을 보고 `orca emulator attach <이름>`으로 켭니다. 안드로이드 스튜디오의 Device Manager에서 켜도 됩니다.
2. 앱을 켭니다.

```
cd mobile
npm install
npx expo start --android
```

앱은 기본으로 배포된 게시판에 연결됩니다. 누구나 보는 사이트이므로 시험 글은 PC에서 켠 백엔드에 올리세요. 백엔드를 켜고(`cd backend`, `uv run board-api`), 가상 휴대폰이 PC의 8000번에 닿게 통로를 연 뒤, 그 주소를 넣어 앱을 켭니다.

```
adb reverse tcp:8000 tcp:8000
EXPO_PUBLIC_API_URL=http://127.0.0.1:8000 npx expo start --android
```

`adb`는 안드로이드 SDK의 `platform-tools` 폴더에 있습니다.

## 시험

`tests/app_emulator.mjs`가 Orca 에뮬레이터 명령(`orca emulator tap`, `type`, `gesture`, `ax`)으로 가상 휴대폰의 앱을 실제로 눌러 봅니다. 프롬프트 복사, 글 올리기(틀린 값이 거절되는지 포함), 고치기, 댓글, 검색, 지우기를 차례로 하고 화면을 그림으로 남깁니다. 시험 글은 끝에 지웁니다.

앱을 PC의 백엔드에 연결해 목록 화면에 둔 뒤 저장소의 맨 위 폴더에서 돌립니다.

```
node tests/app_emulator.mjs <그림을 둘 폴더>
```

타입 검사는 `npm run typecheck`, 프로젝트 진단은 `npx expo-doctor`입니다.

## 설치 파일

지금은 Expo Go 안에서 여는 데까지 확인했습니다. 실제 휴대폰에 설치하는 파일(APK)은 `npx expo run:android`나 EAS Build로 만들 수 있지만 이 저장소에서는 만들어 보지 않았습니다.
