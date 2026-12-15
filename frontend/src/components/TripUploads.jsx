import { useEffect, useRef, useState } from 'react'
import { getUploads, uploadFile } from '../api.js'

export default function TripUploads({ tripId }) {
  const [files, setFiles] = useState([])
  const [uploading, setUploading] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const inputRef = useRef(null)

  async function load() {
    try {
      setFiles(await getUploads(tripId))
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
      return '예약 확인서는 아직 일정에 넣지 않습니다'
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
    try {
      const result = await uploadFile(tripId, file)
      setMessage(resultText(result))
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
          accept="application/pdf,.pdf"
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
        {error && <div className="alert alert-danger mt-3 mb-0">{error}</div>}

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
