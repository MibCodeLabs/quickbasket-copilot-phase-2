import { useState } from 'react'

// Every request goes to our backend through the same-origin dev proxy.
const API = {
  login: '/api/login',
  stream: '/api/chat/stream',
  tickets: '/api/tickets',
  logout: '/api/logout',
}

async function request(path, body, token) {
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`
  const response = await fetch(path, {
    method: body === undefined ? 'GET' : 'POST',
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const result = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(result.detail || 'Request failed')
  return result
}

function freshChatId() {
  return crypto.randomUUID()
}

export default function CustomerChat() {
  const [customerId, setCustomerId] = useState('')
  const [last4, setLast4] = useState('')
  const [session, setSession] = useState(null)
  const [chatId, setChatId] = useState(freshChatId)
  const [text, setText] = useState('')
  const [messages, setMessages] = useState([])
  const [steps, setSteps] = useState([])
  const [streamReply, setStreamReply] = useState('')
  const [busy, setBusy] = useState(false)
  const [tickets, setTickets] = useState([])
  const [showTickets, setShowTickets] = useState(false)
  const [error, setError] = useState('')

  async function login(event) {
    event.preventDefault()
    setError('')
    try {
      const result = await request(API.login, {
        customer_id: customerId.trim(),
        last4: last4.trim(),
      })
      setSession(result)
      setChatId(freshChatId())
      setMessages([])
      setLast4('')
    } catch (err) {
      setError(err.message || String(err))
    }
  }

  async function send(message) {
    const clean = message.trim()
    if (!clean || busy || !session) return
    setBusy(true)
    setError('')
    setText('')
    setSteps([])
    setStreamReply('')
    setMessages((old) => [...old, { role: 'customer', text: clean }])
    try {
      const response = await fetch(API.stream, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${session.token}`,
          Accept: 'text/event-stream',
        },
        body: JSON.stringify({ chat_id: chatId, message: clean }),
      })
      if (!response.ok) {
        const payload = await response.json().catch(() => ({}))
        throw new Error(payload.detail || 'Request failed')
      }
      if (!response.body || !(response.body instanceof ReadableStream)) {
        throw new Error('Streaming is unavailable')
      }

      // Handles "event: step", "event: chunk" and "event: done".
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let done = null
      let reply = ''
      while (true) {
        const { value, done: finished } = await reader.read()
        if (finished) break
        buffer += decoder.decode(value, { stream: true })
        const blocks = buffer.split('\n\n')
        buffer = blocks.pop() || ''
        for (const block of blocks) {
          const lines = block.split('\n')
          const name = lines.find((line) => line.startsWith('event: '))?.slice(7).trim() || ''
          const raw = lines.find((line) => line.startsWith('data: '))?.slice(6).trim() || '{}'
          const payload = JSON.parse(raw)
          if (name === 'step') {
            setSteps((old) => [...old, `Using ${payload.tool}`])
          } else if (name === 'chunk') {
            reply += payload.text
            setStreamReply(reply)
          } else if (name === 'done') {
            done = payload
          }
        }
      }
      const final = done || { reply, sources: [], ticket: null }
      setMessages((old) => [
        ...old,
        {
          role: 'assistant',
          text: final.reply,
          sources: final.sources || [],
          ticket: final.ticket || null,
        },
      ])
    } catch (err) {
      setError(err.message || String(err))
    } finally {
      setSteps([])
      setStreamReply('')
      setBusy(false)
    }
  }

  async function loadTickets() {
    if (!session) return
    try {
      const result = await request(API.tickets, undefined, session.token)
      setTickets(result.tickets || [])
      setShowTickets(true)
    } catch (err) {
      setError(err.message || String(err))
    }
  }

  function newChat() {
    setChatId(freshChatId())
    setMessages([])
    setSteps([])
    setStreamReply('')
    setError('')
  }

  async function logout() {
    try {
      if (session) await request(API.logout, {}, session.token)
    } catch (err) {
      setSession(null)
    }
    setSession(null)
    setMessages([])
    setSteps([])
    setStreamReply('')
    setTickets([])
    setShowTickets(false)
    setCustomerId('')
    setError('')
  }

  if (!session) {
    return (
      <main className="layout">
        <section className="login">
          <h1>QuickBasket customer chat</h1>
          <form onSubmit={login}>
            <label>
              Customer ID
              <input
                value={customerId}
                onChange={(event) => setCustomerId(event.target.value)}
                placeholder="C-101"
              />
            </label>
            <label>
              Last 4 phone digits
              <input
                value={last4}
                onChange={(event) => setLast4(event.target.value)}
                placeholder="4567"
              />
            </label>
            <button type="submit">Log in</button>
          </form>
          {error && <p className="error">{error}</p>}
        </section>
      </main>
    )
  }

  return (
    <main className="layout">
      <section className="chat">
        <header>
          <h1>QuickBasket customer chat</h1>
          <span>{session.name}</span>
        </header>
        <div className="actions">
          <button
            type="button"
            onClick={() => send('I want to talk to a real person')}
            disabled={busy}
          >
            Talk to a person
          </button>
          <button type="button" onClick={loadTickets}>My tickets</button>
          <button type="button" onClick={newChat}>New chat</button>
          <button type="button" onClick={logout}>Log out</button>
        </div>
        <div className="messages">
          {messages.map((item, index) => (
            <div key={index} className={`message ${item.role}`}>
              <strong>{item.role}:</strong> {item.text}
              {item.sources && item.sources.length > 0 && (
                <div className="sources">
                  {item.sources.map((source, position) => (
                    <p key={position}>From: {source}</p>
                  ))}
                </div>
              )}
              {item.ticket && (
                <p className="ticket">
                  Ticket {item.ticket.ticket_id} — {item.ticket.status}
                </p>
              )}
            </div>
          ))}
          {steps.length > 0 && (
            <p className="steps">{steps[steps.length - 1]}</p>
          )}
          {streamReply && (
            <div className="message assistant">
              <strong>assistant:</strong> {streamReply}
            </div>
          )}
          {busy && <p className="typing">typing…</p>}
        </div>
        {error && <p className="error">{error}</p>}
        <form
          onSubmit={(event) => {
            event.preventDefault()
            send(text)
          }}
        >
          <input
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="Type your message"
          />
          <button type="submit" disabled={busy}>Send</button>
        </form>
      </section>
      {showTickets && (
        <aside className="panel">
          <h2>My tickets</h2>
          <ul>
            {tickets.map((ticket) => (
              <li key={ticket.ticket_id}>
                <strong>{ticket.ticket_id}</strong> ({ticket.status}) — {ticket.summary}
                {ticket.staff_reply && <p>Staff reply: {ticket.staff_reply}</p>}
              </li>
            ))}
          </ul>
        </aside>
      )}
    </main>
  )
}
