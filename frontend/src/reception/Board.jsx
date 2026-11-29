import { useState } from 'react'
import { ArrowRight } from 'lucide-react'
import { time, usePoll } from '../api.js'
import VisitTable, { DEPARTMENTS, GROUPS } from './VisitCard.jsx'

const CARDS = ['delayed', 'missing', 'summary', 'on_time']
const SHORT = 6

// The steps each team acts on. Reception sees everything.
const MINE = {
  nurse: ['sample_taken'],
  lab: ['sample_taken', 'in_lab', 'result_ready'],
  doctor: ['with_doctor', 'test_ordered', 'doctor_review', 'summary_approved'],
}

export default function Dashboard({ role, pick, go }) {
  const { data, error } = usePoll(role, '/board')
  const { data: messages } = usePoll(role, '/messages?history=true', 6000)
  const [filter, setFilter] = useState(null)
  const all = data?.rows || []
  const mine = all.filter((r) => !MINE[role] || MINE[role].includes(r.step))
  const chosen = filter ? mine.filter((r) => r.group === filter) : mine
  const rows = filter ? chosen : chosen.slice(0, SHORT)
  const busiest = Math.max(1, ...DEPARTMENTS.map(([, steps]) => all.filter((r) => steps.includes(r.step)).length))

  return (
    <>
      {error && <p className="error">{error}</p>}
      <div className="cards">
        {CARDS.map((id) => {
          const [label, tone, Icon] = GROUPS[id]
          return (
            <button key={id} className={'tile ' + tone} aria-pressed={filter === id} onClick={() => setFilter(filter === id ? null : id)}>
              <span className="glyph"><Icon size={26} aria-hidden="true" /></span>
              <span><small>{label}</small><strong>{data ? mine.filter((r) => r.group === id).length : '-'}</strong></span>
            </button>
          )
        })}
      </div>
      <div className="dash">
        <section className="panel">
          <div className="panel-head">
            <h2>{filter ? GROUPS[filter][0] : MINE[role] ? 'Your queue' : 'Needs attention'}</h2>
            <button className="more" onClick={() => go('patients')}>All patients<ArrowRight size={16} aria-hidden="true" /></button>
          </div>
          {rows.length > 0 && <VisitTable rows={rows} pick={pick} />}
          {data && !rows.length && <p className="empty">Nothing is waiting here.</p>}
          {!filter && mine.length > SHORT && <p className="muted">Showing the {SHORT} most urgent of {mine.length}.</p>}
        </section>
        <div className="aside">
          <section className="panel">
            <div className="panel-head"><h2>Departments</h2><span className="muted">{all.length} patients in</span></div>
            {DEPARTMENTS.map(([name, steps]) => {
              const here = all.filter((r) => steps.includes(r.step))
              const late = here.filter((r) => r.group === 'delayed').length
              return (
                <div className="dep" key={name}>
                  <span>{name}</span>
                  <span className="meter" aria-hidden="true">
                    <i style={{ width: `${((here.length - late) / busiest) * 100}%` }} />
                    <i className="over" style={{ width: `${(late / busiest) * 100}%` }} />
                  </span>
                  <strong>{here.length}</strong>
                  {late > 0 && <span className="sr">{late} delayed</span>}
                </div>
              )
            })}
          </section>
          <section className="panel">
            <div className="panel-head"><h2>Messages</h2><button className="more" onClick={() => go('messages')}>All<ArrowRight size={16} aria-hidden="true" /></button></div>
            {(messages || []).slice(0, 3).map((m) => (
              <div className="feed" key={m.id}>
                <i className={m.reply ? 'done' : 'missing'} />
                <span><strong>{m.file_number}</strong> {m.reply || m.note}<small>{time(m.replied_at || m.at)} · {m.replied_by || m.by}</small></span>
              </div>
            ))}
            {messages && !messages.length && <p className="empty">No messages yet.</p>}
          </section>
        </div>
      </div>
    </>
  )
}
