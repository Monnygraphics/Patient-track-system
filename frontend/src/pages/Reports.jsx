import { usePoll } from '../api.js'

export default function Reports({ role }) {
  const { data, error } = usePoll(role, '/reports', 10000)
  if (!data) return <p className="center">{error || 'Loading...'}</p>
  const widest = Math.max(1, ...data.steps.map((s) => Math.max(s.average_minutes || 0, s.expected_minutes)))
  const tiles = [['Patients', data.patients, 'now'], ['In progress', data.open, 'missing'], ['Delayed now', data.delayed, 'late'], ['Completed', data.complete, 'done']]

  return (
    <section className="page">
      <h1>Reports</h1>
      <div className="stats">
        {tiles.map(([label, value, tone]) => <div key={label} className={'stat ' + tone}><span className="num">{value}</span><span className="cap">{label}</span></div>)}
      </div>
      <article className="card">
        <h2>Time per step</h2>
        <p className="muted">Average of finished steps against the expected time.</p>
        {data.steps.map((s) => (
          <div className="measure" key={s.key}>
            <div className="row"><strong>{s.label}</strong><span>{s.average_minutes === null ? 'No data' : `${s.average_minutes} min`} · expected {s.expected_minutes}</span></div>
            <span className="track" aria-hidden="true">
              <i className={s.average_minutes > s.expected_minutes ? 'over' : ''} style={{ width: `${((s.average_minutes || 0) / widest) * 100}%` }} />
              <em style={{ left: `${(s.expected_minutes / widest) * 100}%` }} />
            </span>
            <span className="muted">{s.completed} finished · {s.over} ran over · {s.waiting} at this step now</span>
          </div>
        ))}
      </article>
      <article className="card">
        <h2>Messages</h2>
        <p>Sent: <strong>{data.messages.sent}</strong></p>
        <p>Answered: <strong>{data.messages.answered}</strong></p>
        <p>Average reply time: <strong>{data.messages.average_reply_minutes === null ? 'No replies yet' : `${data.messages.average_reply_minutes} min`}</strong></p>
        {data.missing > 0 && <p className="warn">{data.missing} visits have a missing update.</p>}
      </article>
    </section>
  )
}
