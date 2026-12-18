import { useEffect, useState } from 'react'
import { api } from '../api.js'

export default function TripMemo({ tripId }) {
  const [saved, setSaved] = useState('')
  const [text, setText] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    let cancelled = false
    api(`/api/trips/${tripId}/memo`)
      .then((data) => {
        if (!cancelled) {
          setSaved(data.content)
          setText(data.content)
          setError('')
          setNotice('')
        }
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
    setNotice('')
    try {
      const memo = await api(`/api/trips/${tripId}/memo`, {
        method: 'PUT',
        body: JSON.stringify({ content: text }),
      })
      setSaved(memo.content)
      setText(memo.content)
      setNotice('저장했습니다.')
    } catch (err) {
      setError(err.message)
    }
  }

  async function remove() {
    if (!window.confirm('메모를 지울까요?')) return
    setError('')
    setNotice('')
    try {
      await api(`/api/trips/${tripId}/memo`, { method: 'DELETE' })
      setSaved('')
      setText('')
      setNotice('지웠습니다.')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="card mt-3">
      <div className="card-header">
        <i className="bi bi-journal-text me-2"></i>메모
      </div>
      <form className="card-body" onSubmit={save}>
        <textarea
          className="form-control"
          rows={5}
          maxLength={2000}
          placeholder="이 여행에 대한 메모를 적어 보세요."
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <div className="d-flex justify-content-between align-items-center mt-2">
          <span className="text-muted small">{text.length} / 2000</span>
          <div className="d-flex gap-2">
            {saved !== '' && (
              <button
                type="button"
                className="btn btn-outline-danger"
                onClick={remove}
              >
                지우기
              </button>
            )}
            <button
              className="btn btn-primary"
              disabled={!text.trim() || text === saved}
            >
              저장
            </button>
          </div>
        </div>
        {notice && <div className="alert alert-success mt-3 mb-0">{notice}</div>}
        {error && <div className="alert alert-danger mt-3 mb-0">{error}</div>}
      </form>
    </div>
  )
}
