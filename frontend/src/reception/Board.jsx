import { useState } from 'react'
import { PartyPopper } from 'lucide-react'
import { usePoll } from '../api.js'
import VisitCard, { GROUPS } from './VisitCard.jsx'

const SHOWN = ['delayed', 'missing', 'summary', 'on_time']

// The steps each team acts on.
const MINE = {
  nurse: ['sample_taken'],
  lab: ['sample_taken', 'in_lab', 'result_ready'],
  doctor: ['with_doctor', 'test_ordered', 'doctor_review', 'summary_approved'],
}

export default function Board({ role, pick, completed }) {
  const { data, error } = usePoll(role, '/board')
  const [filter, setFilter] = useState(null)
  const [everyone, setEveryone] = useState(!MINE[role])
  const scoped = (data?.rows || []).filter((r) => everyone || MINE[role].includes(r.step))
  const rows = scoped.filter((r) => !filter || r.group === filter)

  return (
    <section className="board" aria-label="Visit board">
      <div className="stats">
        {SHOWN.map((id) => {
          const [label, tone, Icon] = GROUPS[id]
          return (
            <button key={id} className={'stat ' + tone} aria-pressed={filter === id} onClick={() => setFilter(filter === id ? null : id)}>
              <Icon size={20} aria-hidden="true" />
              <span className="num">{data ? scoped.filter((r) => r.group === id).length : '-'}</span>
              <span className="cap">{label}</span>
            </button>
          )
        })}
      </div>
      <div className="board-head">
        <h2>{everyone ? 'Visits in progress' : 'Your queue'} <span className="count">{rows.length}</span></h2>
        <div className="row">
          {MINE[role] && (
            <div className="toggle">
              <button aria-pressed={!everyone} onClick={() => setEveryone(false)}>Mine</button>
              <button aria-pressed={everyone} onClick={() => setEveryone(true)}>All</button>
            </div>
          )}
          <button onClick={completed}>Completed{data ? ` (${data.counts.complete})` : ''}</button>
        </div>
      </div>
      {error && <p className="error">{error}</p>}
      <ul className="queue">
        {rows.map((r, i) => <VisitCard key={r.id} row={r} index={i} pick={pick} />)}
      </ul>
      {data && !rows.length && <p className="clear"><PartyPopper size={28} aria-hidden="true" />All clear. Nothing is waiting here.</p>}
    </section>
  )
}
