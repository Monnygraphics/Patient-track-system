import { useState } from 'react'
import { usePoll } from '../api.js'
import VisitCard from '../reception/VisitCard.jsx'

const FILTERS = {
  all: ['All', () => true],
  open: ['In progress', (r) => r.group !== 'complete'],
  delayed: ['Delayed', (r) => r.group === 'delayed'],
  complete: ['Completed', (r) => r.group === 'complete'],
}

export default function Patients({ role, pick, start }) {
  const { data, error } = usePoll(role, '/board?everyone=true')
  const [filter, setFilter] = useState(start)
  const [text, setText] = useState('')
  const wanted = text.trim().toLowerCase().replace(/\./g, '')
  const rows = (data?.rows || [])
    .filter(FILTERS[filter][1])
    .filter((r) => !wanted || (r.file_number + ' ' + r.initials.replace(/\./g, '')).toLowerCase().includes(wanted))
    .sort((a, b) => a.id - b.id)

  return (
    <section className="page">
      <h1>Patients</h1>
      <input type="search" aria-label="Filter by file number or initials" placeholder="Filter by file number or initials" value={text} onChange={(e) => setText(e.target.value)} />
      <div className="filters">
        {Object.entries(FILTERS).map(([key, [label, test]]) => (
          <button key={key} aria-pressed={filter === key} onClick={() => setFilter(key)}>{label}{data && ` (${data.rows.filter(test).length})`}</button>
        ))}
      </div>
      {error && <p className="error">{error}</p>}
      {!data && !error && <p className="muted">Loading...</p>}
      <ul className="queue">{rows.map((r, i) => <VisitCard key={r.id} row={r} index={i} pick={pick} />)}</ul>
      {data && !rows.length && <p className="card">No patients match.</p>}
    </section>
  )
}
