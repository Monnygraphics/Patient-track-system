import { useEffect, useState } from 'react'
import { TriangleAlert, UserPlus } from 'lucide-react'
import { call } from '../api.js'

const EMPTY = { full_name: '', date_of_birth: '', phone: '', reason_for_visit: '', allergies: '' }

export default function Register({ role, staff, open }) {
  const [form, setForm] = useState(EMPTY)
  const [problem, setProblem] = useState('')
  const [different, setDifferent] = useState(false)
  const [busy, setBusy] = useState(false)
  const similar = problem.startsWith('Similar name')
  const today = new Date().toLocaleDateString('en-CA')

  // Suggest the next test phone number.
  useEffect(() => {
    call(role, '/board?everyone=true')
      .then((d) => setForm((f) => (f.phone ? f : { ...f, phone: `0700 000 ${String(d.rows.length + 1).padStart(3, '0')}` })))
      .catch(() => {})
  }, [role])

  const set = (key) => (e) => {
    setForm({ ...form, [key]: e.target.value })
    if (key === 'full_name') { setProblem(''); setDifferent(false) }
  }

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const patient = await call(role, '/patients', 'POST', { ...form, by: staff, confirm_different: different })
      open(patient.id)
    } catch (err) {
      setProblem(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="page narrow">
      <h1>Register a patient</h1>
      <p className="muted">The visit starts at Registered as soon as you save.</p>
      <form className="card" onSubmit={submit}>
        <label>Full name<input required minLength={3} maxLength={80} autoComplete="off" value={form.full_name} onChange={set('full_name')} /></label>
        <label>Date of birth<input required type="date" min="1900-01-01" max={today} value={form.date_of_birth} onChange={set('date_of_birth')} /></label>
        <label>Phone (test numbers: 0700 000 XXX)<input required inputMode="tel" pattern="0700 000 [0-9]{3}" value={form.phone} onChange={set('phone')} /></label>
        <label>Reason for visit<input maxLength={120} value={form.reason_for_visit} onChange={set('reason_for_visit')} /></label>
        <label>Allergies<input maxLength={120} placeholder="None recorded" value={form.allergies} onChange={set('allergies')} /></label>
        {problem && <p className={similar ? 'warn' : 'error'} role="alert">{similar && <TriangleAlert size={18} aria-hidden="true" />}{problem}</p>}
        {similar && (
          <label className="check"><input type="checkbox" checked={different} onChange={(e) => setDifferent(e.target.checked)} />I checked. This is a different person.</label>
        )}
        <button className="primary big" disabled={busy || (similar && !different)}><UserPlus size={20} aria-hidden="true" />Register and start visit</button>
      </form>
    </section>
  )
}
