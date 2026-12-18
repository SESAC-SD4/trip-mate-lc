import { useEffect, useState } from 'react'
import { api } from '../api.js'

export default function TripMemo({ tripId }) {
  const [memos, setMemos] = useState([])
  const [content, setContent] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    api(`/api/trips/${tripId}/memos`)
      .then((data) => {
        if (!cancelled) {
          setMemos(data)
          setError('')
        }
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [tripId])

  async function add(e) {
    e.preventDefault()
    setError('')
    try {
      const memo = await api(`/api/trips/${tripId}/memos`, {
        method: 'POST',
        body: JSON.stringify({ content }),
      })
      setMemos([...memos, memo])
      setContent('')
    } catch (err) {
      setError(err.message)
    }
  }

  async function remove(memo) {
    setError('')
    try {
      await api(`/api/trips/${tripId}/memos/${memo.id}`, { method: 'DELETE' })
      setMemos(memos.filter((m) => m.id !== memo.id))
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="card mt-3">
      <div className="card-header">
        <i className="bi bi-journal-text me-2"></i>메모
      </div>
      <div className="card-body">
        <form onSubmit={add}>
          <textarea
            className="form-control"
            rows={3}
            placeholder="메모를 적어 보세요"
            value={content}
            onChange={(e) => setContent(e.target.value)}
            maxLength={1000}
          />
          <div className="d-flex justify-content-between align-items-center mt-2">
            <span className="text-muted small">{content.length} / 1000</span>
            <button className="btn btn-primary" disabled={!content.trim()}>
              추가
            </button>
          </div>
        </form>

        {error && <div className="alert alert-danger mt-3 mb-0">{error}</div>}

        {memos.length === 0 && !error && (
          <p className="text-muted mt-3 mb-0">아직 메모가 없습니다.</p>
        )}
        {memos.length > 0 && (
          <ul className="list-group mt-3">
            {memos.map((memo) => (
              <li
                className="list-group-item d-flex justify-content-between align-items-start gap-2"
                key={memo.id}
              >
                <span style={{ whiteSpace: 'pre-wrap' }}>{memo.content}</span>
                <button
                  className="btn btn-sm btn-outline-danger"
                  aria-label="메모 삭제"
                  onClick={() => remove(memo)}
                >
                  <i className="bi bi-trash"></i>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
