import { useEffect, useState } from 'react'
import { api } from '../api.js'

const MAX_LENGTH = 2000

export default function TripMemo({ tripId }) {
  const [content, setContent] = useState('')
  const [saved, setSaved] = useState('')
  const [loaded, setLoaded] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    setLoaded(false)
    api(`/api/trips/${tripId}/memo`)
      .then((data) => {
        if (cancelled) return
        setContent(data.content)
        setSaved(data.content)
        setError('')
        setMessage('')
        setLoaded(true)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [tripId])

  async function save(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    try {
      const data = await api(`/api/trips/${tripId}/memo`, {
        method: 'PUT',
        body: JSON.stringify({ content }),
      })
      setSaved(data.content)
      setMessage('저장했습니다.')
    } catch (err) {
      setError(err.message)
    }
  }

  function change(e) {
    setContent(e.target.value)
    setMessage('')
  }

  return (
    <div className="card mt-3">
      <div className="card-header">
        <i className="bi bi-journal-text me-2"></i>메모
      </div>
      <form className="card-body" onSubmit={save}>
        <textarea
          className="form-control"
          rows={4}
          placeholder="이 여행에 대한 메모를 남겨 보세요"
          value={content}
          onChange={change}
          maxLength={MAX_LENGTH}
          disabled={!loaded}
        />
        <div className="d-flex align-items-center gap-2 mt-2">
          <button className="btn btn-primary" disabled={!loaded || content === saved}>
            저장
          </button>
          {message && <span className="text-success small">{message}</span>}
          <span className="ms-auto text-muted small">
            {content.length} / {MAX_LENGTH}
          </span>
        </div>
        {error && <div className="alert alert-danger mt-3 mb-0">{error}</div>}
      </form>
    </div>
  )
}
