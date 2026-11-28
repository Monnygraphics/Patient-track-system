import { useState } from 'react'
import { AlertTriangle, CircleCheck, Clock, FileClock, MessageSquare } from 'lucide-react'
import { usePoll } from '../api.js'

const GROUPS = [
  ['delayed', 'Delayed', 'late', AlertTriangle],
  ['missing', 'Update missing', 'missing', FileClock],
  ['summary', 'Awaiting summary', 'now', Clock],
  ['on_time', 'On time', 'done', CircleCheck],
]

// Initials and file numbers only: patients may see this screen.
export default function Board({ role, pick }) {
  const { data, error } = usePoll(role, '/board')
  const [filter, setFilter] = useState(null)
  const rows = (data?.rows || []).filter((r) => !filter || r.group === filter)

  return (
    <section className="board" aria-label="Desk board">
      <div className="board-head">
        <h2>Desk board</h2>
        <p className="muted">{data ? `${data.rows.length} visits open, ${data.counts.complete} complete` : 'Loading...'}</p>
      </div>
      {error && <p className="error">{error}</p>}
      <div className="stats">
        {GROUPS.map(([id, label, tone, Icon]) => (
          <button key={id} className={'stat ' + tone} aria-pressed={filter === id} onClick={() => setFilter(filter === id ? null : id)}>
            <span className="num">{data?.counts[id] ?? '-'}</span>
            <span className="cap"><Icon size={15} aria-hidden="true" />{label}</span>
          </button>
        ))}
      </div>
      <ul className="queue">
        {rows.map((r) => {
          const [, label, tone] = GROUPS.find(([id]) => id === r.group)
          return (
            <li key={r.id}>
              <button onClick={() => pick(r)}>
                <span className="who"><strong>{r.file_number}</strong><span>{r.initials}</span></span>
                <span className="grow"><span>{r.label}</span>
                  {r.asked && <small><MessageSquare size={13} aria-hidden="true" />{r.reply || 'Update requested'}</small>}
                </span>
                <span className="mins">{r.actual_minutes === null ? '' : `${r.actual_minutes} of ${r.expected_minutes} min`}</span>
                <span className={'pill ' + tone}>{label}</span>
              </button>
            </li>
          )
        })}
        {data && !rows.length && <li className="empty">Nothing in this group.</li>}
      </ul>
    </section>
  )
}
