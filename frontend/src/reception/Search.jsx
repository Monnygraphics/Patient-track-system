import { useEffect, useState } from 'react'
import { Search as Lens, TriangleAlert } from 'lucide-react'
import { call, day, time } from '../api.js'

export function Similar({ list }) {
  if (!list.length) return null
  return <p className="warn"><TriangleAlert size={18} aria-hidden="true" />Similar name: {list.map((p) => `${p.full_name} (${p.file_number})`).join(', ')}. Check before selecting.</p>
}

const greeting = () => {
  const hour = new Date().getHours()
  return hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'
}

export default function Search({ role, staff, open, picked }) {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState(null)
  const [error, setError] = useState('')
  const [checking, setChecking] = useState(null)
  const verify = role === 'reception' || role === 'nurse'
  const select = (p) => (verify ? setChecking(p) : open(p.id))

  const find = (text) => {
    setError('')
    return call(role, '/patients?q=' + encodeURIComponent(text))
      .then((list) => { setResults(list); return list })
      .catch((err) => { setResults(null); setError(err.message); return [] })
  }

  // A row picked on the desk board goes through the same identity check.
  useEffect(() => {
    if (!picked) return
    setQuery(picked.file_number)
    find(picked.file_number).then((list) => list[0] && select(list[0]))
  }, [picked])

  const search = (e) => {
    e.preventDefault()
    if (query.trim().length < 2) { setResults(null); setError('Type at least 2 characters.'); return }
    find(query.trim())
  }

  return (
    <section className="search">
      <div className="hero">
        <p>{greeting()}, {staff}</p>
        <h1>Who are you looking for?</h1>
        <form onSubmit={search}>
          <div className="field">
            <Lens size={22} aria-hidden="true" />
            <input autoFocus={window.innerWidth > 700} enterKeyHint="search" aria-label="Name or file number" placeholder="Name or file number" value={query} onChange={(e) => setQuery(e.target.value)} />
          </div>
          <button className="sun">Search</button>
        </form>
      </div>
      {error && <p className="error">{error}</p>}
      {results && !results.length && <p className="card">No patient found. Check the spelling or file number.</p>}
      {results?.map((p) => (
        <article className="card result" key={p.id}>
          <div className="row">
            <div>
              <h2>{p.full_name}</h2>
              <p className="muted">{p.age} years · Born {day(p.date_of_birth)} · {p.file_number} · Checked in {time(p.checked_in_at)}</p>
            </div>
            <button className="primary" onClick={() => select(p)}>Select</button>
          </div>
          <Similar list={p.similar_names} />
        </article>
      ))}
      {checking && (
        <div className="overlay" onKeyDown={(e) => e.key === 'Escape' && setChecking(null)}>
          <div className="card dialog" role="dialog" aria-modal="true" aria-label="Confirm identity">
            <h2>Confirm with the patient</h2>
            <p>Ask for the date of birth and check-in time.</p>
            <dl>
              <div><dt>Full name</dt><dd>{checking.full_name}</dd></div>
              <div><dt>File number</dt><dd>{checking.file_number}</dd></div>
              <div><dt>Date of birth</dt><dd>{day(checking.date_of_birth)}</dd></div>
              <div><dt>Checked in</dt><dd>{time(checking.checked_in_at)}</dd></div>
            </dl>
            <Similar list={checking.similar_names} />
            <div className="row">
              <button className="primary" autoFocus onClick={() => open(checking.id)}>Yes, open profile</button>
              <button onClick={() => setChecking(null)}>Back</button>
            </div>
          </div>
        </div>
      )}
    </section>
  )
}
