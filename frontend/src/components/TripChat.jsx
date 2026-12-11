import { useState } from 'react'
import { chatStream, getChatHistory } from '../api.js'

import { useEffect } from 'react'

export default function TripChat({ tripId, onDone }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)

  useEffect(() => {
    async function load() {
      const history = await getChatHistory(tripId)
      setMessages(history)
    }
    load()
  }, [tripId])

  function updateLast(change) {
    setMessages((prev) => {
      const last = prev[prev.length - 1]
      return [...prev.slice(0, -1), change(last)]
    })
  }

  async function send(e) {
    e.preventDefault()
    if (sending || !input.trim()) return
    const question = input
    setMessages([...messages, { role: 'user', content: question }, { role: 'assistant', content: '' }])
    setInput('')
    setSending(true)

    try {
      await chatStream(question, tripId, (text) => {
        updateLast((last) => ({ ...last, content: last.content + text }))
      }, (sources) => {
        updateLast((last) => ({ ...last, sources: sources }))
      })
      onDone()
    } catch {
      updateLast((last) => ({ ...last, content: last.content + ' (답을 받지 못했습니다. 다시 시도해 주세요.)' }))
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="card">
      <div className="card-header">
        <i className="bi bi-chat-dots me-2"></i>여행 도우미
      </div>
      <div className="card-body overflow-auto" style={{ maxHeight: 480 }}>
        {messages.length === 0 && (
          <p className="text-muted mb-0">예: "1일차에 불국사랑 첨성대를 넣어 줘"</p>
        )}
        {messages.map((message, index) => (
          <div key={index} className={message.role === 'user' ? 'text-end' : ''}>
            <p className={message.role === 'user' ? 'd-inline-block p-2 rounded bg-primary text-white' : 'd-inline-block p-2 rounded bg-light'}>
              {message.content}
            </p>
            {message.sources && message.sources.length > 0 && (
              <details className="small text-muted border-start border-2 ps-2 ms-1 mb-3">
                <summary style={{ cursor: 'pointer' }}>
                  <i className="bi bi-quote me-1"></i>인용한 글 {message.sources.length}개
                </summary>
                <ul className="list-unstyled mb-0 mt-1">
                  {message.sources.map((name) => (
                    <li key={name}>“{name}”</li>
                  ))}
                </ul>
              </details>
            )}
          </div>
        ))}
      </div>
      <form className="card-footer input-group" onSubmit={send}>
        <input className="form-control" type="text" value={input} disabled={sending} onChange={(e) => setInput(e.target.value)} />
        <button className="btn btn-primary" disabled={sending}>
          {sending ? '보내는 중...' : '보내기'}
        </button>
      </form>
    </div>
  )
}
