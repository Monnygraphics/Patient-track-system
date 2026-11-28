import { useState } from 'react'
import { time } from '../api.js'

const TEAM = { lab: 'lab', doctor: 'doctor' }

export default function Messages({ patient, role, staff, settings, act, busy }) {
  const [note, setNote] = useState('')
  const [sent, setSent] = useState(false)
  const canSend = (role === 'reception' || role === 'nurse') && patient.notify_to

  const send = async (e) => {
    e.preventDefault()
    setSent(false)
    if (await act(`/patients/${patient.id}/messages`, 'POST', { by: staff, note: note.trim() })) {
      setNote('')
      setSent(true)
    }
  }

  return (
    <article className="card">
      <h2>{canSend ? `Notify the ${TEAM[patient.notify_to]}` : 'Messages'}</h2>
      {canSend && (
        <form className="stack" onSubmit={send}>
          <div className="chips">
            {settings.quick_messages.map((m) => <button type="button" key={m} aria-pressed={note === m} onClick={() => setNote(m)}>{m}</button>)}
          </div>
          <textarea aria-label="Message" rows={2} maxLength={200} placeholder="Message" value={note} onChange={(e) => { setNote(e.target.value); setSent(false) }} />
          <button className="primary" disabled={busy || !note.trim()}>Send notification</button>
          {sent && <p role="status">Notification sent.</p>}
          <p className="muted">To phone instead, use the desk phone: lab extension {settings.lab_extension}.</p>
        </form>
      )}
      {!patient.messages.length && <p className="muted">No messages yet.</p>}
      {[...patient.messages].reverse().map((m) => (
        <div className="message" key={m.id}>
          <p><strong>{time(m.at)} · {m.by}</strong> to {m.to_role}: {m.note}</p>
          {m.reply
            ? <p className="reply">{time(m.replied_at)} · {m.replied_by}: {m.reply}</p>
            : m.to_role === role
              ? <div className="chips">{settings.quick_replies.map((r) => <button key={r} disabled={busy} onClick={() => act(`/messages/${m.id}/reply`, 'POST', { by: staff, reply: r })}>{r}</button>)}</div>
              : <p className="muted">Waiting for a reply.</p>}
        </div>
      ))}
    </article>
  )
}
