import { useEffect, useRef, useState } from 'react'
import { addBooking, getBookings, getUploads, uploadFile } from '../api.js'

export default function TripUploads({ tripId }) {
  const [files, setFiles] = useState([])
  const [bookings, setBookings] = useState([])
  const [pending, setPending] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const inputRef = useRef(null)

  async function load() {
    try {
      setFiles(await getUploads(tripId))
      setBookings(await getBookings(tripId))
    } catch (err) {
      setError(err.message)
    }
  }

  async function onForceAdd() {
    setError('')
    try {
      await addBooking(tripId, pending)
      setMessage(`예약을 일정에 넣었습니다: ${pending.title}`)
      setPending(null)
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => {
    load()
  }, [tripId])

  function resultText(result) {
    if (result.kind === '안내 문서') {
      return `${result.file_name} ${result.pages}쪽을 저장했습니다. 채팅에서 물어보세요`
    }
    if (result.kind === '예약 확인서') {
      if (result.in_trip && result.booking) {
        return `예약을 일정에 넣었습니다: ${result.booking.title}`
      }
      return ''
    }
    if (result.kind === '관련 없음') {
      return '여행 서류가 아닙니다'
    }
    return '글을 읽을 수 없는 PDF입니다. 스캔한 파일일 수 있습니다'
  }

  async function onPick(e) {
    const file = e.target.files[0]
    e.target.value = ''
    if (!file) return

    setUploading(true)
    setMessage('')
    setError('')
    setPending(null)
    try {
      const result = await uploadFile(tripId, file)
      setMessage(resultText(result))
      if (result.kind === '예약 확인서' && result.in_trip === false && result.booking) {
        setPending(result.booking)
      }
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="card mt-3">
      <div className="card-header">
        <i className="bi bi-file-earmark-pdf me-2"></i>여행 서류
      </div>
      <div className="card-body">
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf,.pdf,image/*"
          className="d-none"
          onChange={onPick}
        />
        <button
          className="btn btn-outline-primary"
          disabled={uploading}
          onClick={() => inputRef.current.click()}
        >
          여행 서류 올리기
        </button>
        {uploading && <span className="ms-2 text-muted">읽는 중…</span>}

        {message && <div className="alert alert-info mt-3 mb-0">{message}</div>}
        {pending && (
          <div className="alert alert-warning mt-3 mb-0">
            <div className="fw-bold">여행 기간과 날짜가 다릅니다</div>
            <div>
              {pending.title} · {pending.start}
            </div>
            <div className="mt-2">
              <button className="btn btn-sm btn-warning me-2" onClick={onForceAdd}>
                그래도 넣기
              </button>
              <button className="btn btn-sm btn-outline-secondary" onClick={() => setPending(null)}>
                취소
              </button>
            </div>
          </div>
        )}
        {error && <div className="alert alert-danger mt-3 mb-0">{error}</div>}

        {bookings.length > 0 && (
          <ul className="list-group mt-3">
            {bookings.map((b, i) => (
              <li className="list-group-item" key={i}>
                <span className="badge text-bg-primary me-2">{b.kind}</span>
                <strong>{b.title}</strong>
                <div className="small text-muted">
                  {b.start} ~ {b.end}
                  {b.location && ` · ${b.location}`}
                </div>
              </li>
            ))}
          </ul>
        )}

        {files.length > 0 && (
          <ul className="list-group mt-3">
            {files.map((f) => (
              <li className="list-group-item" key={f.file_name}>
                {f.file_name}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
