import { useState } from 'react'

// Every request goes to our backend through the same-origin dev proxy.
const API = {
  login: '/api/login',
  chat: '/api/chat',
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
    setMessages((old) => [...old, { role: 'customer', text: clean }])
    try {
      const result = await request(
        API.chat,
        { chat_id: chatId, message: clean },
        session.token,
      )
      setMessages((old) => [
        ...old,
        {
          role: 'assistant',
          text: result.reply,
          sources: result.sources || [],
          ticket: result.ticket || null,
        },
      ])
    } catch (err) {
      setError(err.message || String(err))
    } finally {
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
