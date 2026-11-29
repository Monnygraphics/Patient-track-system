import { useState } from 'react'
import { AlertTriangle, ChevronRight, CircleCheck, Clock, FileClock, MessageSquare, PartyPopper } from 'lucide-react'
import { usePoll } from '../api.js'
import Ring from '../Ring.jsx'

const GROUPS = [
  ['delayed', 'Delayed', 'late', AlertTriangle],
  ['missing', 'Update missing', 'missing', FileClock],
  ['summary', 'Needs summary', 'now', Clock],
  ['on_time', 'On time', 'done', CircleCheck],
]

// The steps each team acts on.
const MINE = {
  nurse: ['sample_taken'],
  lab: ['sample_taken', 'in_lab', 'result_ready'],
  doctor: ['with_doctor', 'test_ordered', 'doctor_review', 'summary_approved'],
}

// Initials and file numbers only: patients may see this screen.
export default function Board({ role, pick }) {
  const { data, error } = usePoll(role, '/board')
  const [filter, setFilter] = useState(null)
  const [everyone, setEveryone] = useState(!MINE[role])
  const scoped = (data?.rows || []).filter((r) => everyone || MINE[role].includes(r.step))
  const rows = scoped.filter((r) => !filter || r.group === filter)

  return (
    <section className="board" aria-label="Visit board">
      <div className="stats">
        {GROUPS.map(([id, label, tone, Icon]) => (
          <button key={id} className={'stat ' + tone} aria-pressed={filter === id} onClick={() => setFilter(filter === id ? null : id)}>
            <Icon size={20} aria-hidden="true" />
            <span className="num">{data ? scoped.filter((r) => r.group === id).length : '-'}</span>
            <span className="cap">{label}</span>
          </button>
        ))}
      </div>
      <div className="board-head">
        <h2>{everyone ? 'Visits in progress' : 'Your queue'} <span className="count">{rows.length}</span></h2>
        {MINE[role] && (
          <div className="toggle">
            <button aria-pressed={!everyone} onClick={() => setEveryone(false)}>Mine</button>
            <button aria-pressed={everyone} onClick={() => setEveryone(true)}>All</button>
          </div>
        )}
      </div>
      {error && <p className="error">{error}</p>}
      <ul className="queue">
        {rows.map((r, i) => {
          const [, label, tone] = GROUPS.find(([id]) => id === r.group)
          const over = r.actual_minutes - r.expected_minutes
          return (
            <li key={r.id} style={{ '--i': Math.min(i, 10) }}>
              <button className={'visit ' + tone} onClick={() => pick(r)}>
                <Ring value={r.actual_minutes === null ? 0 : r.actual_minutes / r.expected_minutes} tone={tone}>{r.initials.replace(/\./g, '').slice(0, 2)}</Ring>
                <span className="info">
                  <strong>{r.label}</strong>
                  <span>{r.file_number}{r.actual_minutes !== null && ` · ${r.actual_minutes} of ${r.expected_minutes} min`}</span>
                  <span className="tags">
                    <span className={'pill ' + tone}>{r.group === 'delayed' ? `${over} min late` : label}</span>
                    {r.asked && <span className="pill ask"><MessageSquare size={12} aria-hidden="true" />{r.reply || 'Update asked'}</span>}
                  </span>
                </span>
                <ChevronRight className="go" size={20} aria-hidden="true" />
              </button>
            </li>
          )
        })}
      </ul>
      {data && !rows.length && <p className="clear"><PartyPopper size={28} aria-hidden="true" />All clear. Nothing is waiting here.</p>}
    </section>
  )
}
