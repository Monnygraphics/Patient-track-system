import { time, usePoll } from '../api.js'

export default function Activity() {
  const { data, error } = usePoll('', '/admin/activity', 5000)
  return (
    <section className="panel">
      <div className="panel-head"><h2>Account activity</h2><span className="muted">Latest 100</span></div>
      {error && <p className="error">{error}</p>}
      <div className="scroll">
        <table className="users">
          <thead><tr><th>When</th><th>Who</th><th>What</th><th>Account</th></tr></thead>
          <tbody>
            {data?.map((a) => (
              <tr key={a.id}>
                <td data-label="When">{new Date(a.at).toLocaleDateString('en-GB', { day: '2-digit', month: 'short' })}, {time(a.at)}</td>
                <td data-label="Who">{a.actor}</td>
                <td data-label="What">{a.action}</td>
                <td data-label="Account">{a.target || '-'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
