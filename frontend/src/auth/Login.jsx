import { useEffect, useState } from 'react'
import { ArrowLeft, Clock, Eye, EyeOff, Lock, Mail, MapPin, Phone, Plus, Route, ShieldCheck, UserRound } from 'lucide-react'
import { call } from '../api.js'

function Contacts({ back }) {
  const [admins, setAdmins] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { call('', '/auth/contacts').then(setAdmins).catch((e) => setError(e.message)) }, [])

  return (
    <div className="form-side">
      <button className="link" onClick={back}><ArrowLeft size={18} aria-hidden="true" />Back to sign in</button>
      <h2>Need an account?</h2>
      <p className="muted">Only an administrator can add you. Contact one of the people below.</p>
      {error && <p className="error">{error}</p>}
      {admins?.map((a) => (
        <article className="contact" key={a.full_name}>
          <span className="avatar now">{a.full_name.split(' ').map((w) => w[0]).slice(0, 2).join('')}</span>
          <div>
            <strong>{a.full_name}</strong>
            <span className="muted">Administrator · {a.department}</span>
            {a.email && <span className="line"><Mail size={15} aria-hidden="true" />{a.email}</span>}
            {a.phone && <span className="line"><Phone size={15} aria-hidden="true" />{a.phone}</span>}
          </div>
        </article>
      ))}
      <div className="send">
        <strong>Send them</strong>
        <ul><li>Your full name</li><li>Your job: reception, nurse, lab or doctor</li><li>Your staff number</li><li>Your work email or phone</li></ul>
      </div>
    </div>
  )
}

export default function Login({ signedIn }) {
  const [hospital, setHospital] = useState(null)
  const [signUp, setSignUp] = useState(false)
  const [form, setForm] = useState({ username: '', password: '' })
  const [show, setShow] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => { call('', '/settings').then(setHospital).catch(() => {}) }, [])

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      signedIn(await call('', '/auth/login', 'POST', form))
    } catch (err) {
      setError(err.message)
      setForm((f) => ({ ...f, password: '' }))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login">
      <section className="welcome">
        <div className="logo"><span className="mark" aria-hidden="true"><Plus size={26} strokeWidth={3.5} /></span>
          <span><strong>{hospital?.name || 'Hospital'}</strong><small>{hospital?.system_name}</small></span></div>
        <h1>Every patient visit, in clear view.</h1>
        <p>Know where each patient is, what comes next and what to tell them.</p>
        <ul>
          <li><Route size={20} aria-hidden="true" />Follow each visit from registration to next steps</li>
          <li><Clock size={20} aria-hidden="true" />See delays before anyone has to ask</li>
          <li><ShieldCheck size={20} aria-hidden="true" />Each team sees only what its work needs</li>
        </ul>
        {hospital && <p className="where"><MapPin size={16} aria-hidden="true" />{hospital.address} · {hospital.hours}</p>}
      </section>
      <section className="form-area">
        {signUp ? <Contacts back={() => setSignUp(false)} /> : (
          <form className="form-side" onSubmit={submit}>
            <h2>Sign in</h2>
            <p className="muted">Use your staff account.</p>
            <label>Username
              <span className="field"><UserRound size={18} aria-hidden="true" />
                <input required autoFocus autoComplete="username" autoCapitalize="none" spellCheck={false} value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} /></span>
            </label>
            <label>Password
              <span className="field"><Lock size={18} aria-hidden="true" />
                <input required type={show ? 'text' : 'password'} autoComplete="current-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
                <button type="button" className="eye" aria-label={show ? 'Hide password' : 'Show password'} onClick={() => setShow(!show)}>{show ? <EyeOff size={18} /> : <Eye size={18} />}</button></span>
            </label>
            {error && <p className="error" role="alert">{error}</p>}
            <button className="primary big" disabled={busy}>{busy ? 'Signing in...' : 'Sign in'}</button>
            <p className="switch">Don't have an account? <button type="button" className="link" onClick={() => setSignUp(true)}>Sign up</button></p>
            <p className="muted">Forgot your password? Ask an administrator to reset it.</p>
          </form>
        )}
      </section>
    </div>
  )
}
