import { useState } from 'react'
import { call, day, time } from '../api.js'

export function Similar({ list }) {
  if (!list.length) return null
  return <p className="warn">Similar name: {list.map((p) => `${p.full_name} (${p.file_number})`).join(', ')}. Check before selecting.</p>
}

export default function Search({ role, open }) {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState(null)
  const [error, setError] = useState('')
  const [checking, setChecking] = useState(null)
  const verify = role === 'reception' || role === 'nurse'

  const search = (e) => {
    e.preventDefault()
    setError('')
    if (query.trim().length < 2) { setResults(null); setError('Type at least 2 characters.'); return }
    call(role, '/patients?q=' + encodeURIComponent(query.trim()))
      .then(setResults)
      .catch((err) => { setResults(null); setError(err.message) })
  }

  return (
    <section className="search">
      <h1>Find a patient</h1>
      <form onSubmit={search}>
        <input autoFocus aria-label="Name or file number" placeholder="Name or file number" value={query} onChange={(e) => setQuery(e.target.value)} />
        <button className="primary">Search</button>
      </form>
      {error && <p className="error">{error}</p>}
      {results && !results.length && <p>No patient found. Check the spelling or file number.</p>}
      {results?.map((p) => (
        <article className="card" key={p.id}>
          <div className="row">
            <div>
              <h2>{p.full_name}</h2>
              <p className="muted">{p.age} years · Born {day(p.date_of_birth)} · {p.file_number} · Checked in {time(p.checked_in_at)}</p>
            </div>
            <button className="primary" onClick={() => (verify ? setChecking(p) : open(p.id))}>Select</button>
          </div>
          <Similar list={p.similar_names} />
        </article>
      ))}
      {checking && (
        <div className="overlay">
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
