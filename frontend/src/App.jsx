import { useEffect, useState } from 'react'
import { ConciergeBell, FlaskConical, Plus, Stethoscope, Syringe, UserRound } from 'lucide-react'
import { call } from './api.js'
import Search from './reception/Search.jsx'
import Board from './reception/Board.jsx'
import Profile from './reception/Profile.jsx'
import Inbox from './staff/Inbox.jsx'

const ROLES = {
  reception: ['Reception', ConciergeBell],
  nurse: ['Nurse', Syringe],
  lab: ['Lab', FlaskConical],
  doctor: ['Doctor', Stethoscope],
}

export default function App() {
  const [settings, setSettings] = useState(null)
  const [error, setError] = useState('')
  const [role, setRole] = useState('reception')
  const [names, setNames] = useState({ reception: 'Reception A', nurse: 'Nurse A', lab: 'Lab A', doctor: 'Doctor A' })
  const [patient, setPatient] = useState(null)
  const [picked, setPicked] = useState(null)
  const staff = names[role].trim() || ROLES[role][0]

  useEffect(() => {
    call('reception', '/settings').then(setSettings).catch((e) => setError(e.message))
  }, [])

  if (!settings) return <p className="center">{error || 'Loading...'}</p>

  const open = (id) => { setPicked(null); setPatient(id); window.scrollTo(0, 0) }
  const switchRole = (next) => { setRole(next); setPatient(null); setPicked(null); window.scrollTo(0, 0) }

  return (
    <div className="shell">
      <aside className="rail">
        <button className="brand" onClick={() => open(null)} title={settings.name}>
          <span className="mark" aria-hidden="true"><Plus size={24} strokeWidth={3.5} /></span>
          <span><strong>{settings.short_name}</strong><span>{settings.system_name}</span></span>
        </button>
        <nav aria-label="View">
          {Object.entries(ROLES).map(([id, [label, Icon]]) => (
            <button key={id} aria-pressed={role === id} onClick={() => switchRole(id)}><Icon size={22} aria-hidden="true" /><span>{label}</span></button>
          ))}
        </nav>
        <label className="staff">
          <UserRound size={18} aria-hidden="true" />
          <input aria-label="Staff name" value={names[role]} maxLength={60} onChange={(e) => setNames({ ...names, [role]: e.target.value })} />
        </label>
        <p className="place">{settings.address}<br />{settings.hours}</p>
      </aside>
      <main>
        <Inbox role={role} staff={staff} settings={settings} open={open} />
        {patient
          ? <Profile key={role + patient} id={patient} role={role} staff={staff} settings={settings} back={() => open(null)} />
          : (
            <div className="home">
              <Search key={role} role={role} staff={staff} open={open} picked={picked} />
              <Board key={'board' + role} role={role} pick={(row) => setPicked({ ...row, at: Date.now() })} />
            </div>
          )}
      </main>
    </div>
  )
}
