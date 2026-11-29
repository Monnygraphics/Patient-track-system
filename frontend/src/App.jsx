import { useEffect, useState } from 'react'
import { BarChart3, CircleHelp, Home, Menu, MessageSquare, Plus, Settings as Cog, UserPlus, UserRound, Users } from 'lucide-react'
import { call, usePoll } from './api.js'
import Search from './reception/Search.jsx'
import Board from './reception/Board.jsx'
import Profile from './reception/Profile.jsx'
import Inbox from './staff/Inbox.jsx'
import Patients from './pages/Patients.jsx'
import Register from './pages/Register.jsx'
import Messages from './pages/Messages.jsx'
import Reports from './pages/Reports.jsx'
import Settings from './pages/Settings.jsx'
import Help from './pages/Help.jsx'

export const ROLES = { reception: 'Reception', nurse: 'Nurse', lab: 'Lab', doctor: 'Doctor' }

// Saved on this device only.
function useSaved(key, start) {
  const [value, setValue] = useState(() => {
    try { return JSON.parse(localStorage.getItem(key)) ?? start } catch { return start }
  })
  useEffect(() => {
    try { localStorage.setItem(key, JSON.stringify(value)) } catch { /* private window */ }
  }, [key, value])
  return [value, setValue]
}

// The address keeps the page, so the phone's back button works.
function useRoute() {
  const read = () => window.location.hash.replace(/^#\/?/, '') || 'home'
  const [route, setRoute] = useState(read)
  useEffect(() => {
    const change = () => { setRoute(read()); window.scrollTo(0, 0) }
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  return [route, (next) => { window.location.hash = '/' + next }]
}

export default function App() {
  const [settings, setSettings] = useState(null)
  const [error, setError] = useState('')
  const [role, setRole] = useSaved('pts-role', 'reception')
  const [names, setNames] = useSaved('pts-names', { reception: 'Reception A', nurse: 'Nurse A', lab: 'Lab A', doctor: 'Doctor A' })
  const [large, setLarge] = useSaved('pts-large', false)
  const [picked, setPicked] = useState(null)
  const [route, go] = useRoute()
  const staff = (names[role] || '').trim() || ROLES[role]
  const { data: inbox } = usePoll(role, role === 'lab' || role === 'doctor' ? '/messages' : null)
  const waiting = inbox?.length || 0

  useEffect(() => {
    call('reception', '/settings').then(setSettings).catch((e) => setError(e.message))
  }, [])
  useEffect(() => { document.documentElement.classList.toggle('large', large) }, [large])

  if (!settings) return <p className="center">{error || 'Loading...'}</p>

  const [page, id] = route.split('/')
  const verify = role === 'reception' || role === 'nurse'
  const open = (patientId) => { setPicked(null); go('patient/' + patientId) }
  // Front desk always confirms identity first.
  const pick = (row) => {
    if (!verify) { open(row.id); return }
    setPicked({ ...row, at: Date.now() })
    go('home')
  }
  const switchRole = (next) => { setRole(next); setPicked(null); go('home') }
  const setName = (value) => setNames({ ...names, [role]: value })

  const links = [
    ['home', 'Home', Home],
    ['patients', 'Patients', Users],
    ...(verify ? [['register', 'Register', UserPlus]] : []),
    ['messages', 'Messages', MessageSquare],
    ['reports', 'Reports', BarChart3, 'extra'],
    ['settings', 'Settings', Cog, 'extra'],
    ['help', 'Help', CircleHelp, 'extra'],
    ['more', 'More', Menu, 'phone-only'],
  ]
  const section = page === 'completed' || page === 'patient' ? 'patients' : page

  let body
  if (page === 'patient' && Number(id)) {
    body = <Profile key={role + id} id={Number(id)} role={role} staff={staff} settings={settings} back={() => go('home')} />
  } else if (page === 'patients' || page === 'completed') {
    body = <Patients key={page + role} role={role} pick={pick} start={page === 'completed' ? 'complete' : 'all'} />
  } else if (page === 'register' && verify) {
    body = <Register role={role} staff={staff} open={open} />
  } else if (page === 'messages') {
    body = <Messages key={role} role={role} staff={staff} settings={settings} pick={pick} />
  } else if (page === 'reports') {
    body = <Reports role={role} />
  } else if (page === 'settings') {
    body = <Settings role={role} name={names[role]} setName={setName} large={large} setLarge={setLarge} settings={settings} saved={setSettings} />
  } else if (page === 'help') {
    body = <Help settings={settings} />
  } else if (page === 'more') {
    body = (
      <section className="page">
        <h1>More</h1>
        {links.filter((l) => l[3] === 'extra').map(([to, label, Icon]) => (
          <button key={to} className="menu-row" onClick={() => go(to)}><Icon size={22} aria-hidden="true" />{label}</button>
        ))}
      </section>
    )
  } else {
    body = (
      <div className="home">
        <Inbox role={role} staff={staff} settings={settings} open={(patientId) => pick({ id: patientId, file_number: 'F-' + String(patientId).padStart(4, '0') })} />
        <Search key={role} role={role} staff={staff} open={open} picked={picked} />
        <Board key={'board' + role} role={role} pick={pick} completed={() => go('completed')} />
      </div>
    )
  }

  return (
    <div className="shell">
      <aside className="rail">
        <button className="brand" onClick={() => { setPicked(null); go('home') }} title={settings.name}>
          <span className="mark" aria-hidden="true"><Plus size={24} strokeWidth={3.5} /></span>
          <span><strong>{settings.short_name}</strong><span>{settings.system_name}</span></span>
        </button>
        <label className="viewer"><span>Viewing as</span>
          <select aria-label="Viewing as" value={role} onChange={(e) => switchRole(e.target.value)}>
            {Object.entries(ROLES).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select>
        </label>
        <nav aria-label="Menu">
          {links.map(([to, label, Icon, kind]) => (
            <button key={to} className={kind || ''} aria-current={section === to || (to === 'more' && ['reports', 'settings', 'help'].includes(section)) ? 'page' : undefined} onClick={() => { setPicked(null); go(to) }}>
              <Icon size={22} aria-hidden="true" /><span>{label}</span>
              {to === 'messages' && waiting > 0 && <b className="badge">{waiting}</b>}
            </button>
          ))}
        </nav>
        <p className="staff"><UserRound size={18} aria-hidden="true" />{staff}</p>
        <p className="place">{settings.address}<br />{settings.hours}</p>
      </aside>
      <main>{body}</main>
    </div>
  )
}
