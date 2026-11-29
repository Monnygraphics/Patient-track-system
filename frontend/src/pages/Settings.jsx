import { useState } from 'react'
import { call } from '../api.js'

export default function Settings({ role, name, setName, large, setLarge, settings, saved }) {
  const [steps, setSteps] = useState(() => settings.steps.map((s) => ({ ...s })))
  const [messages, setMessages] = useState(settings.quick_messages.join('\n'))
  const [note, setNote] = useState('')
  const [problem, setProblem] = useState('')
  const [confirming, setConfirming] = useState(false)

  const change = (i, key, value) => setSteps(steps.map((s, n) => (n === i ? { ...s, [key]: value } : s)))

  const save = async (e) => {
    e.preventDefault()
    setNote('')
    setProblem('')
    try {
      const next = await call(role, '/settings', 'PUT', {
        steps: steps.map((s) => ({ key: s.key, room: s.room, expected_minutes: Number(s.expected_minutes) })),
        quick_messages: messages.split('\n').map((m) => m.trim()).filter(Boolean),
      })
      saved(next)
      setNote('Settings saved.')
    } catch (err) {
      setProblem(err.message)
    }
  }

  const reset = async () => {
    setConfirming(false)
    setProblem('')
    try {
      await call(role, '/reset', 'POST')
      setNote('Starting patients reloaded with fresh timers.')
    } catch (err) {
      setProblem(err.message)
    }
  }

  return (
    <section className="page narrow">
      <h1>Settings</h1>
      {note && <p className="reply" role="status">{note}</p>}
      {problem && <p className="error" role="alert">{problem}</p>}
      <article className="card">
        <h2>This device</h2>
        <label>Your name<input maxLength={60} value={name} onChange={(e) => setName(e.target.value)} /></label>
        <label className="check"><input type="checkbox" checked={large} onChange={(e) => setLarge(e.target.checked)} />Larger text</label>
      </article>
      <form className="card" onSubmit={save}>
        <h2>Visit steps</h2>
        <p className="muted">A step is marked Delayed when it runs past its expected minutes.</p>
        {steps.map((s, i) => (
          <fieldset key={s.key}>
            <legend>{i + 1}. {s.label}</legend>
            <label>Room<input required maxLength={60} value={s.room} onChange={(e) => change(i, 'room', e.target.value)} /></label>
            <label>Minutes<input required type="number" min={1} max={600} value={s.expected_minutes} onChange={(e) => change(i, 'expected_minutes', e.target.value)} /></label>
          </fieldset>
        ))}
        <label>Quick messages, one per line<textarea rows={4} value={messages} onChange={(e) => setMessages(e.target.value)} /></label>
        <button className="primary">Save settings</button>
      </form>
      <article className="card">
        <h2>Patient data</h2>
        <p>Reload the starting set of patients. This removes new registrations, messages and approvals.</p>
        {confirming
          ? <div className="row"><button className="danger" onClick={reset}>Yes, reload patients</button><button onClick={() => setConfirming(false)}>Cancel</button></div>
          : <button onClick={() => setConfirming(true)}>Reload patients</button>}
      </article>
    </section>
  )
}
