import { useState } from 'react'
import { KeyRound, Pencil, Play, Trash2, UserPlus, Pause } from 'lucide-react'
import { call, time, usePoll } from '../api.js'

const ROLE_NAMES = { admin: 'Administrator', reception: 'Reception', nurse: 'Nurse', lab: 'Lab', doctor: 'Doctor' }
const BLANK = { full_name: '', username: '', role: 'reception', department: '', staff_number: '', email: '', phone: '', password: '' }
const when = (iso) => (iso ? `${new Date(iso).toLocaleDateString('en-GB', { day: '2-digit', month: 'short' })}, ${time(iso)}` : 'Never')

// A temporary password the new person must replace.
function temporary() {
  const n = new Uint32Array(3)
  crypto.getRandomValues(n)
  const words = ['Amber', 'Cedar', 'River', 'Lotus', 'Maple', 'Coral', 'Hazel', 'Indigo']
  return `${words[n[0] % 8]}-${words[n[1] % 8]}-${1000 + (n[2] % 9000)}`
}

export default function Users({ me }) {
  const { data, error, reload } = usePoll('', '/admin/users', 10000)
  const [text, setText] = useState('')
  const [role, setRole] = useState('all')
  const [dialog, setDialog] = useState(null)
  const [form, setForm] = useState(BLANK)
  const [problem, setProblem] = useState('')
  const [note, setNote] = useState('')
  const users = data || []
  const rows = users.filter((u) => (role === 'all' || u.role === role) && `${u.full_name} ${u.username} ${u.staff_number}`.toLowerCase().includes(text.trim().toLowerCase()))
  const tiles = [['All users', users.length, 'now'], ['Active', users.filter((u) => u.status === 'active').length, 'done'], ['Suspended', users.filter((u) => u.status === 'suspended').length, 'late'], ['Administrators', users.filter((u) => u.role === 'admin').length, 'missing']]

  const show = (kind, user) => {
    setProblem('')
    setNote('')
    setForm(kind === 'add' ? { ...BLANK, password: temporary() } : kind === 'password' ? { password: temporary() } : { ...user })
    setDialog({ kind, user })
  }

  const run = async (path, method, body, message) => {
    setProblem('')
    try {
      await call('', path, method, body)
      setDialog(null)
      setNote(message)
      reload()
    } catch (e) {
      setProblem(e.message)
    }
  }

  const submit = (e) => {
    e.preventDefault()
    const { kind, user } = dialog
    const details = (({ full_name, role: r, department, staff_number, email, phone }) => ({ full_name, role: r, department, staff_number, email, phone }))(form)
    if (kind === 'add') run('/admin/users', 'POST', { ...details, username: form.username, password: form.password }, `Added ${form.username}. Give them the temporary password: ${form.password}`)
    if (kind === 'edit') run(`/admin/users/${user.id}`, 'PUT', details, `Saved ${user.username}.`)
    if (kind === 'password') run(`/admin/users/${user.id}/password`, 'POST', { password: form.password }, `New temporary password for ${user.username}: ${form.password}`)
    if (kind === 'delete') run(`/admin/users/${user.id}`, 'DELETE', undefined, `Deleted ${user.username}.`)
    if (kind === 'suspend') run(`/admin/users/${user.id}/status`, 'POST', { status: 'suspended' }, `Suspended ${user.username}. They are signed out.`)
  }

  const input = (key, label, extra = {}) => (
    <label>{label}<input value={form[key] || ''} onChange={(e) => setForm({ ...form, [key]: e.target.value })} {...extra} /></label>
  )

  return (
    <section className="page">
      <div className="cards">{tiles.map(([label, value, tone]) => <div className={'tile ' + tone} key={label}><span><small>{label}</small><strong>{value}</strong></span></div>)}</div>
      {note && <p className="reply" role="status">{note}</p>}
      {(error || (!dialog && problem)) && <p className="error">{error || problem}</p>}
      <div className="panel">
        <div className="panel-head wrap">
          <h2>Users</h2>
          <div className="row tools">
            <input type="search" aria-label="Search users" placeholder="Search name, username, staff number" value={text} onChange={(e) => setText(e.target.value)} />
            <select aria-label="Filter by role" value={role} onChange={(e) => setRole(e.target.value)}>
              <option value="all">All roles</option>{Object.entries(ROLE_NAMES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
            <button className="primary" onClick={() => show('add')}><UserPlus size={18} aria-hidden="true" />Add user</button>
          </div>
        </div>
        <div className="scroll">
          <table className="users">
            <thead><tr><th>Name</th><th>Role</th><th>Staff no.</th><th>Contact</th><th>Status</th><th>Last sign in</th><th>Added</th><th>Actions</th></tr></thead>
            <tbody>
              {rows.map((u) => (
                <tr key={u.id}>
                  <td data-label="Name"><strong>{u.full_name}</strong><small>{u.username}{u.id === me.id && ' (you)'}</small></td>
                  <td data-label="Role">{ROLE_NAMES[u.role]}<small>{u.department}</small></td>
                  <td data-label="Staff no.">{u.staff_number}</td>
                  <td data-label="Contact">{u.email || 'No email'}<small>{u.phone}</small></td>
                  <td data-label="Status"><span className={'pill ' + (u.status === 'active' ? 'done' : 'late')}>{u.status === 'active' ? 'Active' : 'Suspended'}</span>{u.must_change_password === 1 && <small>Temporary password</small>}</td>
                  <td data-label="Last sign in">{when(u.last_login)}</td>
                  <td data-label="Added">{when(u.created_at)}<small>by {u.created_by}</small></td>
                  <td data-label="Actions">
                    <div className="acts">
                      <button title="Edit" aria-label={`Edit ${u.username}`} onClick={() => show('edit', u)}><Pencil size={16} /></button>
                      {u.id !== me.id && <>
                        <button title="Reset password" aria-label={`Reset password for ${u.username}`} onClick={() => show('password', u)}><KeyRound size={16} /></button>
                        {u.status === 'active'
                          ? <button title="Suspend" aria-label={`Suspend ${u.username}`} onClick={() => show('suspend', u)}><Pause size={16} /></button>
                          : <button title="Reactivate" aria-label={`Reactivate ${u.username}`} onClick={() => run(`/admin/users/${u.id}/status`, 'POST', { status: 'active' }, `Reactivated ${u.username}.`)}><Play size={16} /></button>}
                        <button title="Delete" className="bin" aria-label={`Delete ${u.username}`} onClick={() => show('delete', u)}><Trash2 size={16} /></button>
                      </>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {data && !rows.length && <p className="empty">No users match.</p>}
      </div>
      {dialog && (
        <div className="overlay" onKeyDown={(e) => e.key === 'Escape' && setDialog(null)}>
          <form className="card dialog" role="dialog" aria-modal="true" onSubmit={submit}>
            <h2>{{ add: 'Add user', edit: 'Edit user', password: 'Reset password', delete: 'Delete user', suspend: 'Suspend user' }[dialog.kind]}</h2>
            {(dialog.kind === 'add' || dialog.kind === 'edit') && <div className="two">
              {input('full_name', 'Full name', { required: true, minLength: 3, maxLength: 80, autoFocus: true })}
              {dialog.kind === 'add' && input('username', 'Username', { required: true, minLength: 3, maxLength: 40, pattern: '[A-Za-z0-9._\\-]+', autoCapitalize: 'none', placeholder: 'nurse.mary' })}
              <label>Role<select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value, department: '' })}>{Object.entries(ROLE_NAMES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
              {input('department', 'Department (blank for the usual one)', { maxLength: 60 })}
              {input('staff_number', 'Staff number (blank to assign)', { maxLength: 20 })}
              {input('email', 'Email', { type: 'email', maxLength: 120 })}
              {input('phone', 'Phone', { maxLength: 30 })}
            </div>}
            {(dialog.kind === 'add' || dialog.kind === 'password') && input('password', 'Temporary password (they must change it)', { required: true, minLength: 8 })}
            {dialog.kind === 'delete' && <p>Delete <strong>{dialog.user.full_name}</strong>? This cannot be undone. Their past entries on patient visits keep their name. To block access for now, suspend instead.</p>}
            {dialog.kind === 'suspend' && <p>Suspend <strong>{dialog.user.full_name}</strong>? They are signed out and cannot sign in until you reactivate them.</p>}
            {problem && <p className="error" role="alert">{problem}</p>}
            <div className="row">
              <button className={dialog.kind === 'delete' || dialog.kind === 'suspend' ? 'danger' : 'primary'}>{{ add: 'Add user', edit: 'Save changes', password: 'Reset password', delete: 'Delete', suspend: 'Suspend' }[dialog.kind]}</button>
              <button type="button" onClick={() => setDialog(null)}>Cancel</button>
            </div>
          </form>
        </div>
      )}
    </section>
  )
}
