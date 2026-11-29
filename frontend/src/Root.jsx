import { useEffect, useState } from 'react'
import App from './App.jsx'
import Login from './auth/Login.jsx'
import PasswordForm from './auth/PasswordForm.jsx'
import { call } from './api.js'

// Nothing in the app loads until the server confirms who is signed in.
export default function Root() {
  const [user, setUser] = useState(undefined)

  const refresh = () => call('', '/auth/me').then(setUser).catch(() => setUser(null))
  useEffect(() => {
    refresh()
    const out = () => setUser(null)
    window.addEventListener('pts-signed-out', out)
    return () => window.removeEventListener('pts-signed-out', out)
  }, [])

  const signOut = async () => {
    await call('', '/auth/logout', 'POST').catch(() => {})
    window.location.hash = ''
    setUser(null)
  }

  if (user === undefined) return <p className="center">Loading...</p>
  if (!user) return <Login signedIn={(u) => { window.location.hash = '/home'; setUser(u) }} />
  if (user.must_change_password) {
    return (
      <div className="gate">
        <div className="card gate-card">
          <h1>Choose your own password</h1>
          <p className="muted">Hello {user.full_name}. Replace the temporary password before you continue.</p>
          <PasswordForm done={refresh} />
          <button className="link" onClick={signOut}>Sign out</button>
        </div>
      </div>
    )
  }
  return <App key={user.id} user={user} signOut={signOut} />
}
