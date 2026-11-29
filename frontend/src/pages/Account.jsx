import { LogOut } from 'lucide-react'
import PasswordForm from '../auth/PasswordForm.jsx'
import { time } from '../api.js'

export default function Account({ user, large, setLarge, signOut }) {
  const facts = [['Name', user.full_name], ['Username', user.username], ['Role', user.role], ['Department', user.department],
    ['Staff number', user.staff_number], ['Email', user.email || 'Not set'], ['Phone', user.phone || 'Not set'], ['Signed in', user.last_login ? time(user.last_login) : 'Now']]
  return (
    <section className="page narrow">
      <article className="card">
        <h2>My account</h2>
        <dl>{facts.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
        <p className="muted">Ask an administrator to change these details.</p>
        <label className="check"><input type="checkbox" checked={large} onChange={(e) => setLarge(e.target.checked)} />Larger text</label>
      </article>
      <article className="card"><h2>Password</h2><PasswordForm /></article>
      <button onClick={signOut}><LogOut size={18} aria-hidden="true" />Sign out</button>
    </section>
  )
}
