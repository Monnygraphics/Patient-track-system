import { useState } from 'react'
import { call, time, usePoll } from '../api.js'

// Lab and doctor see messages waiting for them. Reception and nurse see replies.
export default function Inbox({ role, staff, settings, open }) {
  const { data, reload } = usePoll(role, '/messages', 4000)
  const [seen, setSeen] = useState([])
  const [error, setError] = useState('')
  const answering = role === 'lab' || role === 'doctor'
  const list = (data || []).filter((m) => (answering || m.reply) && !seen.includes(m.id)).slice(0, 4)
  if (!list.length) return null

  const reply = (m, text) => {
    setError('')
    call(role, `/messages/${m.id}/reply`, 'POST', { by: staff, reply: text }).catch((e) => setError(e.message)).finally(reload)
  }

  return (
    <aside className="inbox" aria-live="polite">
      <h2>{answering ? 'Waiting for your reply' : 'Replies'}</h2>
      {error && <p className="error">{error}</p>}
      {list.map((m) => (
        <div className="message" key={m.id}>
          <p>
            <strong>{m.full_name} ({m.file_number})</strong> · {answering
              ? `${time(m.at)} · ${m.by}: ${m.note}`
              : `${time(m.replied_at)} · ${m.replied_by}: ${m.reply}`}
          </p>
          <div className="chips">
            {answering && settings.quick_replies.map((r) => <button key={r} onClick={() => reply(m, r)}>{r}</button>)}
            <button className="primary" onClick={() => open(m.patient_id)}>Open patient</button>
            {!answering && <button onClick={() => setSeen([...seen, m.id])}>Dismiss</button>}
          </div>
        </div>
      ))}
    </aside>
  )
}
