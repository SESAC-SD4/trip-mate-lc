import { useState } from 'react'
import { chatStream } from '../api.js'

function Chat() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [threadId, setThreadId] = useState(()=>{return crypto.randomUUID()})

  async function send(e) {
    e.preventDefault()
    const question = { role: 'user', content: input }
    const answer = { role: 'assistant', content: '' }
    const history = [...messages, question]
    setMessages([...history, answer])
    setInput('')

    const sendMessages = history.map((m) => ({ role: m.role, content: m.content }))

    await chatStream(input, threadId, (text) => {
      setMessages((prev) => {
        const last = prev[prev.length - 1]
        const updated = { ...last, content: last.content + text }
        return [...prev.slice(0, -1), updated]
      })
    }, (sources) => {
      setMessages((prev) => {
        const last = prev[prev.length - 1]
        return [...prev.slice(0, -1), { ...last, sources: sources }]
      })
    })
  }

  return (
    <div className='container py-4'>
      <h1 className="h3 mb-3">
        <i className="bi bi-chat-dots me-2"></i>여행 도우미
      </h1>
      <form className="input-group mb-4" action="" onSubmit={send}>
        <input className="form-control" type="text" value={input} onChange={(e) => { setInput(e.target.value) }}/>
        <button className="btn btn-primary">보내기</button>
      </form>
      {messages.map((message, index) => {
        return (
          <div key={index} className={message.role === 'user' ? 'text-end' : ''}>
            <p className={message.role === 'user' ? 'd-inline-block p-2 rounded bg-primary text-white' : 'd-inline-block p-2 rounded bg-light'}>{message.content}</p>
            {message.sources && message.sources.length > 0 && (
              <details className="small text-muted border-start border-2 ps-2 ms-1 mb-3">
                <summary style={{ cursor: 'pointer' }}>
                  <i className="bi bi-quote me-1"></i>인용한 글 {message.sources.length}개
                </summary>
                <ul className="list-unstyled mb-0 mt-1">
                  {message.sources.map((name) => {
                    return <li key={name}>“{name}”</li>
                  })}
                </ul>
              </details>
            )}
          </div>
        )
      }) }
    </div>
  )
}

export default Chat
