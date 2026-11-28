import { useState } from 'react'
import { call, time } from '../api.js'

const FIELDS = [
  ['next_step', 'What happens next (required)', 140],
  ['go_to', 'Where to go', 60],
  ['tell_patient', 'What to tell the patient (required)', 200],
  ['help_needed', 'Help needed', 60],
]

const pick = (source) => Object.fromEntries(FIELDS.map(([k]) => [k, source?.[k] || '']))

export default function DoctorSummary({ patient, act, busy, reload }) {
  const approved = patient.summary.status === 'approved'
  const [notes, setNotes] = useState(patient.doctor_notes || '')
  const [form, setForm] = useState(() => pick(approved ? patient.summary : patient.summary.draft))
  const [note, setNote] = useState('')
  const base = `/patients/${patient.id}/summary`
  const ready = ['summary_approved', null].includes(patient.current_step)

  const draft = async () => {
    setNote('')
    try {
      const result = await call('doctor', base + '/draft', 'POST', { notes, use_ai: false })
      setForm(pick(result))
      setNote('Template used. Check this draft before approving.')
      reload()
    } catch (e) {
      setNote(e.message)
    }
  }

  const save = async () => {
    setNote('')
    const ok = await act(base, 'PUT', form)
    if (ok) setNote('Saved. Reception sees "Summary pending" until you approve.')
    return ok
  }

  // Approves exactly what is on screen.
  const approve = async () => {
    if (await save() && await act(base + '/approve')) setNote('Approved. Reception can now read it.')
  }

  return (
    <article className={'card summary ' + patient.summary.status}>
      <h2>Front desk summary</h2>
      <p>{approved ? `Approved by ${patient.summary.approved_by} at ${time(patient.summary.approved_at)}. To change it, edit and approve again.` : 'Not approved. Reception cannot see it.'}</p>
      <label>Doctor notes (private)
        <textarea rows={3} maxLength={2000} value={notes} onChange={(e) => setNotes(e.target.value)} />
      </label>
      <button disabled={busy} onClick={draft}>Draft summary</button>
      {FIELDS.map(([key, label, max]) => (
        <label key={key}>{label}
          <input maxLength={max} value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />
        </label>
      ))}
      {note && <p role="status" className="warn">{note}</p>}
      <div className="row">
        <button disabled={busy} onClick={save}>Save</button>
        <button className="primary" disabled={busy || !ready || !form.next_step.trim() || !form.tell_patient.trim()} onClick={approve}>Approve</button>
      </div>
      {!ready && <p className="muted">Finish the earlier steps before approving.</p>}
    </article>
  )
}
