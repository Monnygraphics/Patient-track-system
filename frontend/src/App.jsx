import { useEffect, useState } from 'react'
import { call } from './api.js'
import Search from './reception/Search.jsx'
import Profile from './reception/Profile.jsx'
import Inbox from './staff/Inbox.jsx'

const ROLES = { reception: 'Reception', nurse: 'Nurse', lab: 'Lab', doctor: 'Doctor' }

export default function App() {
  const [settings, setSettings] = useState(null)
  const [error, setError] = useState('')
  const [role, setRole] = useState('reception')
  const [names, setNames] = useState({ reception: 'Reception A', nurse: 'Nurse A', lab: 'Lab A', doctor: 'Doctor A' })
  const [patient, setPatient] = useState(null)
  const staff = names[role].trim() || ROLES[role]

  useEffect(() => {
    call('reception', '/settings').then(setSettings).catch((e) => setError(e.message))
  }, [])

  if (!settings) return <p className="center">{error || 'Loading…'}</p>

  const switchRole = (next) => { setRole(next); setPatient(null) }

  return (
    <>
      <header>
        <div className="brand">
          <strong>{settings.name}</strong>
          <span>{settings.system_name}</span>
        </div>
        <span className="demo">{settings.banner}</span>
        <label className="staff">Staff name
          <input value={names[role]} maxLength={60} onChange={(e) => setNames({ ...names, [role]: e.target.value })} />
        </label>
        <nav aria-label="View">
          {Object.entries(ROLES).map(([id, label]) => (
            <button key={id} aria-pressed={role === id} onClick={() => switchRole(id)}>{label}</button>
          ))}
        </nav>
      </header>
      <main>
        <Inbox role={role} staff={staff} settings={settings} open={setPatient} />
        {patient
          ? <Profile key={role + patient} id={patient} role={role} staff={staff} settings={settings} back={() => setPatient(null)} />
          : <Search key={role} role={role} open={setPatient} />}
      </main>
    </>
  )
}
