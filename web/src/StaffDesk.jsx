import { useEffect, useState } from 'react'

// Every request goes to the local backend through the Vite dev proxy.
const API = {
  chat: '/chat',
  approve: '/approve',
  tickets: '/tickets',
  refunds: '/refunds',
  summary: '/logs/summary',
}

async function request(path, body) {
  const options = body === undefined
    ? {}
    : {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      }
  const response = await fetch(path, options)
  if (!response.ok) {
    const detail = await response.text()
    throw new Error(detail || 'Request failed')
  }
  return response.json()
}

function freshThread() {
  return crypto.randomUUID()
}

export default function StaffDesk() {
  const [thread_id, setThreadId] = useState(freshThread)
  const [text, setText] = useState('')
  const [messages, setMessages] = useState([])
  const [pending, setPending] = useState(null)
  const [reason, setReason] = useState('')
  const [tickets, setTickets] = useState([])
  const [refunds, setRefunds] = useState([])
  const [summary, setSummary] = useState({})
  const [error, setError] = useState('')

  async function loadPanel() {
    try {
      const [ticketList, refundList, counts] = await Promise.all([
        request(API.tickets),
        request(API.refunds),
        request(API.summary),
      ])
      setTickets(ticketList)
      setRefunds(refundList)
      setSummary(counts)
    } catch (err) {
      setError(err.message || String(err))
    }
  }

  useEffect(() => {
    loadPanel()
  }, [])

  async function sendMessage(event) {
    event.preventDefault()
    const message = text.trim()
    if (!message) return
    setText('')
    setError('')
    setPending(null)
    setMessages((old) => [...old, { role: 'customer', text: message }])
    try {
      const result = await request(API.chat, { thread_id, message })
      if (result.pending) {
        setPending(result.pending)
        setMessages((old) => [
          ...old,
          { role: 'copilot', text: 'A refund is waiting for staff approval.' },
        ])
      } else {
        setMessages((old) => [...old, { role: 'copilot', text: result.reply }])
      }
      await loadPanel()
    } catch (err) {
      setError(err.message || String(err))
    }
  }

  function newChat() {
    setThreadId(freshThread())
    setMessages([])
    setPending(null)
    setReason('')
    setError('')
  }

  async function decide(decision) {
    if (!pending) return
    try {
      const result = await request(API.approve, { thread_id, decision, reason })
      setMessages((old) => [
        ...old,
        { role: 'staff', text: `Decision ${decision}: ${result.reply || 'done'}` },
      ])
      setPending(null)
      setReason('')
      await loadPanel()
    } catch (err) {
      setError(err.message || String(err))
    }
  }

  return (
    <main className="layout">
      <section className="chat">
        <header>
          <h1>QuickBasket Support Copilot</h1>
          <button type="button" onClick={newChat}>New chat</button>
        </header>
        <p className="hint">Chat thread: {thread_id}</p>
        <div className="messages">
          {messages.map((item, index) => (
            <div key={index} className={`message ${item.role}`}>
              <strong>{item.role}:</strong> {item.text}
            </div>
          ))}
        </div>
        {error && <p className="error">{error}</p>}
        <form onSubmit={sendMessage}>
          <input
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="Type a customer message"
          />
          <button type="submit">Send</button>
        </form>
      </section>

      <aside className="panel">
        <h2>Staff panel</h2>
        {pending && (
          <div className="pending">
            <h3>Refund waiting for approval</h3>
            <p>Order: {pending.order_id}</p>
            <p>SKU: {pending.sku}</p>
            <p>Reason: {pending.reason}</p>
            <p>Amount: Rs {pending.amount}</p>
            <input
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              placeholder="Reason for your decision"
            />
            <div className="decisions">
              <button type="button" onClick={() => decide('approve')}>Approve</button>
              <button type="button" onClick={() => decide('reject')}>Reject</button>
            </div>
          </div>
        )}

        <h3>Tickets</h3>
        <ul>
          {tickets.map((ticket) => (
            <li key={ticket.ticket_id}>
              {ticket.ticket_id}: {ticket.summary} ({ticket.priority})
            </li>
          ))}
        </ul>

        <h3>Refunds</h3>
        <ul>
          {refunds.map((refund) => (
            <li key={refund.refund_id}>
              {refund.refund_id}: {refund.order_id} / {refund.sku} — Rs {refund.amount}
            </li>
          ))}
        </ul>

        <h3>Log summary</h3>
        <ul>
          {Object.entries(summary).map(([key, value]) => (
            <li key={key}>{key}: {value}</li>
          ))}
        </ul>
        <button type="button" onClick={loadPanel}>Refresh panel</button>
      </aside>
    </main>
  )
}
