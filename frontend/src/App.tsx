import { Link, Route, Routes } from 'react-router'
import ListPage from './pages/ListPage'
import PostFormPage from './pages/PostFormPage'
import PostPage from './pages/PostPage'

export default function App() {
  return (
    <>
      <header className="top">
        <Link className="brand" to="/">웹 서비스 소개 게시판</Link>
        <nav>
          <a className="api" href="/api/docs" target="_blank" rel="noopener">API 문서</a>
          <Link className="button primary" to="/posts/new">서비스 소개하기</Link>
        </nav>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<ListPage />} />
          <Route path="/posts/new" element={<PostFormPage />} />
          <Route path="/posts/:id" element={<PostPage />} />
          <Route path="/posts/:id/edit" element={<PostFormPage />} />
          <Route path="*" element={<p className="empty">없는 주소입니다. <Link to="/">목록으로</Link></p>} />
        </Routes>
      </main>
    </>
  )
}
