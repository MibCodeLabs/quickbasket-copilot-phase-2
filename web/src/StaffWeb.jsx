import { useState } from 'react'

// All staff actions go to our backend; the password is never stored in the browser.
const API = {
  login: '/api/staff/login',
  logout: '/api/staff/logout',
  tickets: '/api/staff/tickets',
}

async function request(path, body, token, method) {
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`
  const response = await fetch(path, {
    method: method || (body === undefined ? 'GET' : 'POST'),
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const result = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(result.detail || 'Request failed')
  return result
}

export default function StaffWeb() {
  const [password, setPassword] = useState('')
  const [token, setToken] = useState('')
  const [tickets, setTickets] = useState([])
  const [overdueOnly, setOverdueOnly] = useState(false)
  const [selected, setSelected] = useState(null)
  const [replyText, setReplyText] = useState('')
  const [rejectReason, setRejectReason] = useState('')
  const [statusChoice, setStatusChoice] = useState('in_progress')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  async function login(event) {
    event.preventDefault()
    setError('')
    setNotice('')
    try {
      const result = await request(API.login, { password })
      setToken(result.token)
      setPassword('')
      const list = await request(API.tickets, undefined, result.token)
      setTickets(list.tickets || [])
    } catch (err) {
      setError(err.message || String(err))
    }
  }

  async function loadList(activeToken, overdue) {
    const path = overdue ? `${API.tickets}?overdue=1` : API.tickets
    const list = await request(path, undefined, activeToken)
    setTickets(list.tickets || [])
  }

  async function toggleOverdue() {
    const next = !overdueOnly
    setOverdueOnly(next)
    setError('')
    try {
      await loadList(token, next)
    } catch (err) {
      setError(err.message || String(err))
    }
  }

  async function openTicket(ticketId) {
    setError('')
    try {
      const detail = await request(`/api/staff/ticket/${ticketId}`, undefined, token)
      setSelected(detail)
      setStatusChoice('in_progress')
    } catch (err) {
      setError(err.message || String(err))
    }
  }

  async function act(path, body, success) {
    setError('')
    setNotice('')
    try {
      const result = await request(path, body, token)
      if (result.ok === false) {
        setError(result.error || 'Action refused')
        return
      }
      setNotice(success)
      await loadList(token, overdueOnly)
      if (selected) await openTicket(selected.ticket_id)
    } catch (err) {
      setError(err.message || String(err))
    }
  }

  async function logout() {
    try {
      await request(API.logout, {}, token)
    } catch (err) {
      setToken('')
    }
    setToken('')
    setTickets([])
    setSelected(null)
    setPassword('')
    setError('')
    setNotice('')
  }

  if (!token) {
    return (
      <main className="layout">
        <section className="login">
          <h1>QuickBasket staff web</h1>
          <form onSubmit={login}>
            <label>
              Staff password
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Enter staff password"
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
          <h1>QuickBasket staff web</h1>
          <button type="button" onClick={logout}>Log out</button>
        </header>
        <div className="actions">
          <button type="button" onClick={toggleOverdue}>
            {overdueOnly ? 'Show all open' : 'Overdue first'}
          </button>
          <button type="button" onClick={() => loadList(token, overdueOnly)}>Refresh</button>
        </div>
        {error && <p className="error">{error}</p>}
        {notice && <p className="notice">{notice}</p>}
        <h2>{overdueOnly ? 'Overdue tickets' : 'Open tickets'}</h2>
        <ul className="ticketlist">
          {tickets.map((ticket) => (
            <li key={ticket.ticket_id}>
              <button type="button" onClick={() => openTicket(ticket.ticket_id)}>
                {ticket.ticket_id} · {ticket.priority} · {ticket.status} — {ticket.summary}
                {ticket.due_at && ` (due ${ticket.due_at})`}
              </button>
            </li>
          ))}
          {tickets.length === 0 && <li>No tickets in this view.</li>}
        </ul>
      </section>

      <aside className="panel">
        <h2>Ticket detail</h2>
        {!selected ? (
          <p>Choose a ticket to see its details.</p>
        ) : (
          <>
            <p><strong>{selected.ticket_id}</strong> · {selected.priority} · {selected.status}</p>
            <p>Reason: {selected.reason} · Category: {selected.category}</p>
            {selected.order_id && <p>Order: {selected.order_id}</p>}
            {selected.due_at && <p>Due: {selected.due_at}</p>}
            <p>Summary: {selected.summary}</p>
            {selected.sku && (
              <p>Refund: {selected.sku} — Rs {selected.amount} ({selected.refund_reason})</p>
            )}
            <p>Chat summary: {selected.chat_summary || '(none)'}</p>
            <p>staff_reply: {selected.staff_reply || '(none)'}</p>
            <p>internal_note: {selected.internal_note || '(none)'}</p>

            <h3>Reply</h3>
            <form
              onSubmit={(event) => {
                event.preventDefault()
                act('/api/staff/reply', { ticket_id: selected.ticket_id, text: replyText }, 'Reply saved')
                setReplyText('')
              }}
            >
              <input
                value={replyText}
                onChange={(event) => setReplyText(event.target.value)}
                placeholder="Write a staff reply"
              />
              <button type="submit">Reply</button>
            </form>

            <h3>Status</h3>
            <form
              onSubmit={(event) => {
                event.preventDefault()
                act('/api/staff/status', { ticket_id: selected.ticket_id, status: statusChoice }, 'Status updated')
              }}
            >
              <select
                value={statusChoice}
                onChange={(event) => setStatusChoice(event.target.value)}
              >
                <option value="in_progress">in_progress</option>
                <option value="waiting_on_customer">waiting_on_customer</option>
                <option value="resolved">resolved</option>
                <option value="closed">closed</option>
                <option value="open">open</option>
              </select>
              <button type="submit">Change status</button>
            </form>

            {selected.reason === 'refund_review' && (
              <>
                <h3>Refund decision</h3>
                <button
                  type="button"
                  onClick={() =>
                    act('/api/staff/approve', { ticket_id: selected.ticket_id }, 'Refund approved')
                  }
                >
                  Approve refund
                </button>
                <form
                  onSubmit={(event) => {
                    event.preventDefault()
                    act('/api/staff/reject', { ticket_id: selected.ticket_id, reason: rejectReason }, 'Refund rejected')
                    setRejectReason('')
                  }}
                >
                  <input
                    value={rejectReason}
                    onChange={(event) => setRejectReason(event.target.value)}
                    placeholder="Reason for rejection"
                  />
                  <button type="submit">Reject refund</button>
                </form>
              </>
            )}
          </>
        )}
      </aside>
    </main>
  )
}
