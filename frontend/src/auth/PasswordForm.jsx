import { useState } from 'react'
import { call } from '../api.js'

export default function PasswordForm({ done }) {
  const [form, setForm] = useState({ current: '', new: '', again: '' })
  const [error, setError] = useState('')
  const [note, setNote] = useState('')
  const field = (key, label, auto) => (
    <label>{label}<input required type="password" autoComplete={auto} value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} /></label>
  )

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setNote('')
    if (form.new !== form.again) { setError('The two new passwords do not match.'); return }
    try {
      await call('', '/auth/password', 'POST', { current: form.current, new: form.new })
      setForm({ current: '', new: '', again: '' })
      setNote('Password changed.')
      done?.()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <form className="stack" onSubmit={submit}>
      {field('current', 'Current password', 'current-password')}
      {field('new', 'New password (8 or more, letters and numbers)', 'new-password')}
      {field('again', 'New password again', 'new-password')}
      {error && <p className="error" role="alert">{error}</p>}
      {note && <p className="reply" role="status">{note}</p>}
      <button className="primary">Change password</button>
    </form>
  )
}
