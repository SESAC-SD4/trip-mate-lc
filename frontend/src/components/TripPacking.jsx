import { useEffect, useState } from 'react'
import { api } from '../api.js'

export default function TripPacking({ tripId }) {
  const [items, setItems] = useState([])
  const [name, setName] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    api(`/api/trips/${tripId}/packing-items`)
      .then((data) => {
        if (!cancelled) {
          setItems(data)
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
      const item = await api(`/api/trips/${tripId}/packing-items`, {
        method: 'POST',
        body: JSON.stringify({ name }),
      })
      setItems([...items, item])
      setName('')
    } catch (err) {
      setError(err.message)
    }
  }

  async function toggle(item) {
    setError('')
    try {
      const updated = await api(`/api/trips/${tripId}/packing-items/${item.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ checked: !item.checked }),
      })
      setItems(items.map((i) => (i.id === updated.id ? updated : i)))
    } catch (err) {
      setError(err.message)
    }
  }

  const doneCount = items.filter((i) => i.checked).length

  return (
    <div className="card mt-3">
      <div className="card-header d-flex justify-content-between">
        <span>
          <i className="bi bi-bag-check me-2"></i>여행 준비물
        </span>
        {items.length > 0 && (
          <span className="text-muted small">
            {doneCount} / {items.length}
          </span>
        )}
      </div>
      <div className="card-body">
        <form className="input-group" onSubmit={add}>
          <input
            className="form-control"
            placeholder="준비물 이름"
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={100}
          />
          <button className="btn btn-primary" disabled={!name.trim()}>
            추가
          </button>
        </form>

        {error && <div className="alert alert-danger mt-3 mb-0">{error}</div>}

        {items.length === 0 && !error && (
          <p className="text-muted mt-3 mb-0">아직 준비물이 없습니다.</p>
        )}
        {items.length > 0 && (
          <ul className="list-group mt-3">
            {items.map((item) => (
              <li className="list-group-item" key={item.id}>
                <label className="d-flex align-items-center gap-2 mb-0">
                  <input
                    className="form-check-input mt-0"
                    type="checkbox"
                    checked={item.checked}
                    onChange={() => toggle(item)}
                  />
                  <span
                    className={item.checked ? 'text-muted' : ''}
                    style={item.checked ? { textDecoration: 'line-through' } : {}}
                  >
                    {item.name}
                  </span>
                </label>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
