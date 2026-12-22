import { useState } from 'react'
import CustomerChat from './CustomerChat.jsx'
import StaffDesk from './StaffDesk.jsx'

export default function App() {
  const [view, setView] = useState('customer')

  return (
    <>
      <nav className="viewbar">
        <button type="button" onClick={() => setView('customer')}>
          Customer chat
        </button>
        <button type="button" onClick={() => setView('staff')}>
          Staff desk
        </button>
      </nav>
      {view === 'customer' ? <CustomerChat /> : <StaffDesk />}
    </>
  )
}
