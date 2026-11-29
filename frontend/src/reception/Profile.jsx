import { useState } from 'react'
import { ArrowLeft, MessageCircle } from 'lucide-react'
import { call, day, stateOf, time, usePoll } from '../api.js'
import { Similar } from './Search.jsx'
import Tracker from './Tracker.jsx'
import Messages from './Messages.jsx'
import DoctorSummary from '../staff/DoctorSummary.jsx'

export default function Profile({ id, role, staff, settings, back }) {
  const { data: p, error, reload } = usePoll(role, `/patients/${id}`)
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)

  if (!p) return <p className="center">{error || 'Loading...'} <button onClick={back}>Back to search</button></p>

  const current = p.steps.find((s) => s.key === p.current_step)
  const state = current ? stateOf(current) : { id: 'done', label: 'Visit complete' }

  const act = async (path, method = 'POST', body = { by: staff }) => {
    setBusy(true)
    setProblem('')
    try {
      await call(role, path, method, body)
      return true
    } catch (e) {
      setProblem(e.message)
      return false
    } finally {
      setBusy(false)
      reload()
    }
  }

  return (
    <section className="profile">
      <button className="link" onClick={back}><ArrowLeft size={18} aria-hidden="true" />New search</button>
      <div className={'identity ' + state.id}>
        <div>
          <h1>{p.full_name}</h1>
          <p className="muted">{p.age} years · Born {day(p.date_of_birth)} · {p.file_number}{p.phone && ` · ${p.phone}`} · Checked in {time(p.checked_in_at)}</p>
        </div>
        <div className="current-step">
          <span className="muted">{current ? 'Now' : 'Status'}</span>
          <strong>{current ? current.label : 'All steps finished'}</strong>
          {current && current.actual_minutes !== null && <span>{current.actual_minutes} of {current.expected_minutes} min</span>}
        </div>
        <span className={'pill big-pill ' + state.id}>{state.label}</span>
      </div>
      <Similar list={p.similar_names} />
      {p.say && (
        <div className="say">
          <MessageCircle size={28} aria-hidden="true" />
          <div><span>Say to the patient</span><p>{p.say}</p></div>
        </div>
      )}
      {(error || problem) && <p className="error" role="alert">{problem || error}</p>}

      <div className="columns">
        <div className="stack">
          <Tracker patient={p} />
          <ol className="steps">
            {p.steps.map((s) => {
              const st = stateOf(s)
              return (
                <li key={s.key} className={st.id}>
                  <span className={'pill ' + st.id}>{st.label}</span>
                  <span className="grow">{s.label}</span>
                  <span>{s.actual_minutes === null ? `Expected ${s.expected_minutes} min` : `${s.actual_minutes} of ${s.expected_minutes} min`}</span>
                </li>
              )
            })}
          </ol>
        </div>

        <div className="stack side">
          {p.can_complete && (
            <button className="primary big" disabled={busy} onClick={() => act(`/patients/${id}/steps/${current.key}/complete`)}>Mark done: {current.label}</button>
          )}
          {p.can_skip_test && (
            <button disabled={busy} onClick={() => act(`/patients/${id}/steps/test_ordered/not-needed`)}>No test needed</button>
          )}
          {(p.reason_for_visit !== undefined || p.test) && (
            <article className="card">
              <h2>Care details</h2>
              {p.reason_for_visit !== undefined && <><p>Reason: <strong>{p.reason_for_visit}</strong></p><p>Allergies: <strong>{p.allergies}</strong></p></>}
              {p.test && <>
                <p>Test: <strong>{p.test.name}</strong> ({p.test.urgency})</p>
                <p>Sample number: <strong>{p.test.sample_number || 'Not yet'}</strong></p>
                {'result' in p.test && <p>Result: <strong>{p.test.result || 'Not ready'}</strong></p>}
              </>}
            </article>
          )}
          <Messages patient={p} role={role} staff={staff} settings={settings} act={act} busy={busy} />
          {role === 'doctor'
            ? <DoctorSummary patient={p} act={act} busy={busy} reload={reload} />
            : p.summary && (
              <article className={'card summary ' + p.summary.status}>
                <h2>Next steps</h2>
                {p.summary.status === 'approved' ? <>
                  <p className="tell">{p.summary.tell_patient}</p>
                  <p>What happens next: <strong>{p.summary.next_step}</strong></p>
                  {p.summary.go_to && <p>Where to go: <strong>{p.summary.go_to}</strong></p>}
                  {p.summary.help_needed && <p>Help needed: <strong>{p.summary.help_needed}</strong></p>}
                  <p className="muted">Approved by {p.summary.approved_by} at {time(p.summary.approved_at)}</p>
                </> : <p className="tell">Summary pending</p>}
              </article>
            )}
        </div>
      </div>
    </section>
  )
}
