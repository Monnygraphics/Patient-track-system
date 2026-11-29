import { useEffect, useState } from 'react'
import { BarChart3, Bell, CircleHelp, Home, Menu, MessageSquare, Plus, Search as Lens, Settings as Cog, UserPlus, Users, History, LogOut, ShieldCheck, UserCog } from 'lucide-react'
import { call, usePoll } from './api.js'
import Search from './reception/Search.jsx'
import Dashboard from './reception/Board.jsx'
import Profile from './reception/Profile.jsx'
import Patients from './pages/Patients.jsx'
import Register from './pages/Register.jsx'
import Messages from './pages/Messages.jsx'
import Reports from './pages/Reports.jsx'
import Settings from './pages/Settings.jsx'
import Help from './pages/Help.jsx'
import Account from './pages/Account.jsx'
import AdminUsers from './admin/Users.jsx'
import Activity from './admin/Activity.jsx'

export const ROLES = { admin: 'Administrator', reception: 'Reception', nurse: 'Nurse', lab: 'Lab', doctor: 'Doctor' }
const STATIONS = { admin: 'User management', reception: 'Reception desk', nurse: 'Nursing station', lab: 'Laboratory', doctor: "Doctor's desk" }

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

export default function App({ user, signOut }) {
  const [settings, setSettings] = useState(null)
  const [error, setError] = useState('')
  const role = user.role
  const isAdmin = role === 'admin'
  const [large, setLarge] = useSaved('pts-large', false)
  const [picked, setPicked] = useState(null)
  const [text, setText] = useState('')
  const [query, setQuery] = useState(null)
  const [route, go] = useRoute()
  const staff = user.full_name
  const { data: inbox } = usePoll(role, role === 'lab' || role === 'doctor' ? '/messages' : null)
  const waiting = inbox?.length || 0

  useEffect(() => {
    call('', '/settings').then(setSettings).catch((e) => setError(e.message))
  }, [])
  useEffect(() => { document.documentElement.classList.toggle('large', large) }, [large])

  if (!settings) return <p className="center">{error || 'Loading...'}</p>

  const [page, id] = route.split('/')
  const verify = role === 'reception' || role === 'nurse'
  const canRegister = role === 'reception'
  const open = (patientId) => { setPicked(null); go('patient/' + patientId) }
  // Front desk always confirms identity first.
  const pick = (row) => {
    if (!verify) { open(row.id); return }
    setPicked({ ...row, at: Date.now() })
    go('home')
  }
  const search = (e) => { e.preventDefault(); setPicked(null); setQuery({ text: text.trim(), at: Date.now() }); go('home') }

  const links = isAdmin ? [
    ['home', 'Users', UserCog],
    ['activity', 'Activity', History],
    ['settings', 'Settings', Cog],
    ['account', 'Account', ShieldCheck],
  ] : [
    ['home', 'Home', Home],
    ['patients', 'Patients', Users],
    ...(canRegister ? [['register', 'Register', UserPlus]] : []),
    ['messages', 'Messages', MessageSquare],
    ['reports', 'Reports', BarChart3, 'extra'],
    ['account', 'Account', ShieldCheck, 'extra'],
    ['help', 'Help', CircleHelp, 'extra'],
    ['more', 'More', Menu, 'phone-only'],
  ]
  const section = page === 'completed' || page === 'patient' ? 'patients' : page

  let body
  if (page === 'account') {
    body = <Account user={user} large={large} setLarge={setLarge} signOut={signOut} />
  } else if (isAdmin) {
    body = page === 'activity' ? <Activity />
      : page === 'settings' ? <Settings role={role} settings={settings} saved={setSettings} />
      : <AdminUsers me={user} />
  } else if (page === 'patient' && Number(id)) {
    body = <Profile key={role + id} id={Number(id)} role={role} staff={staff} settings={settings} back={() => go('home')} />
  } else if (page === 'patients' || page === 'completed') {
    body = <Patients key={page + role} role={role} pick={pick} start={page === 'completed' ? 'complete' : 'all'} />
  } else if (page === 'register' && canRegister) {
    body = <Register role={role} staff={staff} open={open} />
  } else if (page === 'messages') {
    body = <Messages key={role} role={role} staff={staff} settings={settings} pick={pick} />
  } else if (page === 'reports') {
    body = <Reports role={role} />
  } else if (page === 'help') {
    body = <Help settings={settings} />
  } else if (page === 'more') {
    body = (
      <section className="page">
        {links.filter((l) => l[3] === 'extra').map(([to, label, Icon]) => (
          <button key={to} className="menu-row" onClick={() => go(to)}><Icon size={22} aria-hidden="true" />{label}</button>
        ))}
      </section>
    )
  } else {
    body = (
      <>
        <Search key={role} role={role} open={open} picked={picked} query={query} />
        <Dashboard key={'dash' + role} role={role} pick={pick} go={go} />
      </>
    )
  }

  const title = { patients: 'Patients', completed: 'Completed visits', patient: 'Patient visit', register: 'Register a patient', messages: 'Messages', reports: 'Reports', settings: 'Settings', help: 'Help', more: 'More', account: 'My account', activity: 'Activity' }[page] || STATIONS[role]

  return (
    <div className="shell">
      <aside className="rail">
        <button className="brand" onClick={() => { setPicked(null); go('home') }} title={settings.name}>
          <span className="mark" aria-hidden="true"><Plus size={24} strokeWidth={3.5} /></span>
          <span><strong>{settings.short_name}</strong><span>{settings.system_name}</span></span>
        </button>
        <nav aria-label="Menu">
          {links.map(([to, label, Icon, kind]) => (
            <button key={to} className={kind || ''} aria-current={section === to || (to === 'more' && ['reports', 'account', 'help'].includes(section)) ? 'page' : undefined} onClick={() => { setPicked(null); go(to) }}>
              <Icon size={22} aria-hidden="true" /><span>{label}</span>
              {to === 'messages' && waiting > 0 && <b className="badge">{waiting}</b>}
            </button>
          ))}
        </nav>
        <p className="place">{settings.address}<br />{settings.hours}</p>
      </aside>
      <div className="stage">
        <header className="top">
          <div className="titles"><h1>{title}</h1><span>{settings.name}</span></div>
          {!isAdmin && <>
            <form className="find" onSubmit={search} role="search">
              <Lens size={18} aria-hidden="true" />
              <input enterKeyHint="search" aria-label="Search by name or file number" placeholder="Search name or file number" value={text} onChange={(e) => setText(e.target.value)} />
            </form>
            <button className="bell" aria-label={waiting ? `${waiting} messages waiting` : 'Messages'} onClick={() => go('messages')}>
              <Bell size={20} aria-hidden="true" />{waiting > 0 && <b className="badge">{waiting}</b>}
            </button>
          </>}
          <div className="who">
            <button className="me" onClick={() => go('account')} aria-label="My account">
              <span className="avatar now" aria-hidden="true">{staff.split(' ').map((w) => w[0]).slice(0, 2).join('')}</span>
              <span className="meta"><strong>{staff}</strong><small>{ROLES[role]}</small></span>
            </button>
            <button className="out" onClick={signOut} aria-label="Sign out" title="Sign out"><LogOut size={18} aria-hidden="true" /></button>
          </div>
        </header>
        <main>{body}</main>
      </div>
    </div>
  )
}
