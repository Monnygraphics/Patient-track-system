import { useState } from 'react'
import { call, time, usePoll } from '../api.js'

const initials = (name) => name.split(' ').map((w) => w[0] + '.').join('')

export default function Messages({ role, staff, settings, pick }) {
  const { data, error, reload } = usePoll(role, '/messages?history=true', 4000)
  const [problem, setProblem] = useState('')
  const [waitingOnly, setWaitingOnly] = useState(false)
  const rows = (data || []).filter((m) => !waitingOnly || !m.reply)

  const reply = (m, text) => {
    setProblem('')
    call(role, `/messages/${m.id}/reply`, 'POST', { by: staff, reply: text }).catch((e) => setProblem(e.message)).finally(reload)
  }

  return (
    <section className="page">
      <h1>Messages</h1>
      <p className="muted">{role === 'lab' || role === 'doctor' ? 'Messages sent to your team.' : 'Messages sent from your desk and the replies.'}</p>
      <div className="filters">
        <button aria-pressed={!waitingOnly} onClick={() => setWaitingOnly(false)}>All</button>
        <button aria-pressed={waitingOnly} onClick={() => setWaitingOnly(true)}>Waiting for reply</button>
      </div>
      {(problem || error) && <p className="error">{problem || error}</p>}
      {rows.map((m) => (
        <article className="card" key={m.id}>
          <div className="row">
            <strong>{m.file_number} · {initials(m.full_name)}</strong>
            <span className={'pill ' + (m.reply ? 'done' : 'missing')}>{m.reply ? 'Replied' : 'Waiting'}</span>
          </div>
          <p>{time(m.at)} · {m.by} to {m.to_role}: {m.note}</p>
          {m.reply && <p className="reply">{time(m.replied_at)} · {m.replied_by}: {m.reply}</p>}
          {!m.reply && m.to_role === role && <div className="chips">{settings.quick_replies.map((r) => <button key={r} onClick={() => reply(m, r)}>{r}</button>)}</div>}
          <button onClick={() => pick({ id: m.patient_id, file_number: m.file_number })}>Open patient</button>
        </article>
      ))}
      {data && !rows.length && <p className="card">No messages {waitingOnly ? 'waiting' : 'yet'}.</p>}
    </section>
  )
}
